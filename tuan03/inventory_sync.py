"""Đồng bộ tồn kho từ nhiều nhà cung cấp cùng lúc.

Mỗi tầng lo đúng một việc:

    sync_all                                  TaskGroup: chạy mọi nhà cung cấp
     └ sync_supplier  [Semaphore → deadline]  bắt lỗi, trả về SupplierResult
        └ fetch_all   [đi theo next_page]     gom mọi trang
           └ fetch_page  [@retry → timeout]   1 lần thử = 1 request

Lý do thiết kế:

- Retry phân biệt lỗi bằng KIỂU exception. httpx dùng chung HTTPStatusError cho cả
  4xx và 5xx, nên fetch_page tự đổi sang TransientError (thử lại) hoặc
  PermanentError (không thử lại). Nhờ vậy @retry không cần biết gì về httpx.
- fetch_all trả về list, không phải async generator. Báo cáo chỉ tính nhà cung cấp
  ok, nên phải lấy đủ mọi trang rồi mới biết có dùng được dữ liệu hay không.
- Dùng TaskGroup, không dùng gather(return_exceptions=True). sync_supplier đã tự bắt
  lỗi lường trước nên một nhà hỏng không ảnh hưởng nhà khác; còn bug trong code thì
  nổ ra ngay, thay vì nằm lẫn trong danh sách kết quả.
"""

import argparse
import asyncio
import random
import sys
import time
from collections import Counter
from collections.abc import Callable, Coroutine, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import wraps
from typing import Any, ParamSpec, TypeVar

import httpx

from fake_suppliers import FakeSupplierAPI, supplier_url

ATTEMPTS = 5  # vinfast lỗi 40%: thử 5 lần thì xác suất hỏng cả nhà còn khoảng 4%
BASE_DELAY = 0.2  # giây
REQUEST_TIMEOUT = 2.0  # giây, cho MỖI lần thử
SUPPLIER_DEADLINE = 8.0  # giây, cho CẢ nhà cung cấp: mọi trang, mọi lần thử, mọi lần chờ

P = ParamSpec("P")  # "chỗ trống" cho toàn bộ tham số của hàm được bọc
T = TypeVar("T")  # "chỗ trống" cho kiểu trả về của hàm được bọc

# Tên riêng cho sleep của @retry: test thay tên này để không phải chờ thật, mà không
# đụng tới asyncio.sleep ở nơi khác.
_sleep = asyncio.sleep

# Tên ngắn cho "hàm async nhận tham số P, trả về T".
AsyncFunc = Callable[P, Coroutine[Any, Any, T]]

# --- Lỗi ---------------------------------------------------------------------


class SupplierError(Exception):
    """Lỗi gốc: có chuyện với nhà cung cấp, không phải bug của ta."""


class TransientError(SupplierError):
    """Lỗi tạm thời (mất mạng, 5xx, timeout): thử lại có thể được."""


class PermanentError(SupplierError):
    """Lỗi cố định (4xx, dữ liệu sai cấu trúc): thử lại cũng vô ích."""


# --- Model -------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class InventoryItem:
    """Một mặt hàng nhà cung cấp trả về."""

    sku: str
    brand: str
    model: str
    price: int
    stock: int


@dataclass(frozen=True, slots=True)
class Page:
    """Một trang kết quả; next_page là None khi đã hết."""

    items: list[InventoryItem]
    next_page: int | None


@dataclass(frozen=True, slots=True)
class SupplierResult:
    """Kết quả đồng bộ một nhà cung cấp, dù thành công hay thất bại."""

    name: str
    items: list[InventoryItem]  # rỗng nếu lỗi: không dùng dữ liệu lấy dở
    error: str | None  # None nghĩa là ok
    requests: int
    elapsed: float  # giây

    # @property: gọi như thuộc tính (result.ok), không cần dấu ngoặc ().
    @property
    def ok(self) -> bool:
        return self.error is None


# --- Retry -------------------------------------------------------------------


def retry(
    *,
    attempts: int,
    base_delay: float,
    retry_on: tuple[type[Exception], ...],
) -> Callable[[AsyncFunc[P, T]], AsyncFunc[P, T]]:
    """Thử lại hàm async khi gặp lỗi thuộc `retry_on`; lỗi khác thì ném ra ngay.

    `attempts` là TỔNG số lần gọi, tính cả lần đầu. Hết lượt thì ném lại lỗi cuối.

    `retry_on` chỉ nhận Exception. CancelledError là BaseException nên không lọt vào
    đây: deadline và Ctrl+C luôn dừng được, kể cả khi đang chờ giữa hai lần thử.
    """
    if attempts < 1:
        raise ValueError(f"attempts phải >= 1: {attempts}")

    # Tầng 2: nhận hàm cần bọc.
    def decorator(func: AsyncFunc[P, T]) -> AsyncFunc[P, T]:
        # Tầng 3: hàm thay thế, chạy mỗi lần có người gọi.
        @wraps(func)  # giữ lại tên và docstring của hàm gốc
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            for attempt in range(1, attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except retry_on:
                    if attempt == attempts:
                        raise  # hết lượt: ném lại đúng lỗi vừa bắt
                # Backoff: base, base*2, base*4... Jitter: lấy ngẫu nhiên 50-100% mức đó.
                backoff = base_delay * 2 ** (attempt - 1)
                await _sleep(backoff * random.uniform(0.5, 1.0))
            raise AssertionError("không bao giờ tới đây")  # để mypy biết hàm luôn trả về T

        return wrapper

    return decorator


# --- Gọi API -----------------------------------------------------------------


def parse_page(data: Any) -> Page:
    """Đổi JSON thô thành Page; thiếu trường hoặc sai kiểu thì PermanentError."""
    try:
        items = [
            InventoryItem(
                sku=str(raw["sku"]),
                brand=str(raw["brand"]),
                model=str(raw["model"]),
                price=int(raw["price"]),
                stock=int(raw["stock"]),
            )
            for raw in data["items"]
        ]
        next_page = data["next_page"]
        return Page(items, None if next_page is None else int(next_page))
    except (KeyError, TypeError, ValueError) as exc:
        raise PermanentError(f"dữ liệu sai cấu trúc: {exc!r}") from exc


@retry(attempts=ATTEMPTS, base_delay=BASE_DELAY, retry_on=(TransientError,))
async def fetch_page(client: httpx.AsyncClient, name: str, page: int) -> Page:
    """Lấy một trang. Việc chính: đổi mọi lỗi sang TransientError hoặc PermanentError."""
    try:
        # Timeout nằm BÊN TRONG hàm được @retry bọc, nên mỗi lần thử có 2 giây riêng.
        # Đặt cả hai: timeout của httpx cho API thật, asyncio.timeout vì MockTransport
        # bỏ qua timeout của httpx.
        async with asyncio.timeout(REQUEST_TIMEOUT):
            response = await client.get(
                supplier_url(name), params={"page": page}, timeout=REQUEST_TIMEOUT
            )
    except TimeoutError as exc:
        raise TransientError(f"trang {page}: quá {REQUEST_TIMEOUT:g}s không trả lời") from exc
    except httpx.TransportError as exc:  # mất kết nối, DNS, timeout của httpx...
        raise TransientError(f"trang {page}: lỗi mạng: {exc}") from exc
    except httpx.HTTPError as exc:  # các lỗi httpx còn lại, ví dụ nội dung giải nén hỏng
        raise PermanentError(f"trang {page}: {exc}") from exc

    if response.status_code >= 500:
        raise TransientError(f"trang {page}: HTTP {response.status_code}")
    if not response.is_success:
        raise PermanentError(f"trang {page}: HTTP {response.status_code}")

    try:
        data = response.json()
    except ValueError as exc:
        raise PermanentError(f"trang {page}: không phải JSON") from exc
    return parse_page(data)


async def fetch_all(client: httpx.AsyncClient, name: str) -> list[InventoryItem]:
    """Đi theo next_page tới hết. Một trang hỏng thì cả nhà cung cấp hỏng."""
    items: list[InventoryItem] = []
    page: int | None = 1
    while page is not None:
        result = await fetch_page(client, name, page)
        items.extend(result.items)
        page = result.next_page
    return items


# --- Đồng bộ -----------------------------------------------------------------


async def sync_supplier(
    client: httpx.AsyncClient,
    name: str,
    semaphore: asyncio.Semaphore,
    calls: Mapping[str, int],
) -> SupplierResult:
    """Đồng bộ một nhà cung cấp. Lỗi của nhà cung cấp được ghi lại, không ném ra."""
    async with semaphore:  # hết chỗ thì xếp hàng ở đây
        # Đồng hồ và deadline chỉ bắt đầu SAU KHI có chỗ. Nếu không, nhà đang xếp hàng
        # sẽ hết giờ dù chưa gửi request nào.
        start = time.perf_counter()
        items: list[InventoryItem] = []
        error: str | None = None
        try:
            async with asyncio.timeout(SUPPLIER_DEADLINE):
                items = await fetch_all(client, name)
        except TimeoutError:
            error = f"timeout: quá deadline {SUPPLIER_DEADLINE:g}s"
        except SupplierError as exc:
            error = str(exc)
        return SupplierResult(name, items, error, calls[name], time.perf_counter() - start)


async def sync_all(
    client: httpx.AsyncClient,
    names: Iterable[str],
    calls: Mapping[str, int],
    max_concurrency: int = 3,
) -> list[SupplierResult]:
    """Đồng bộ mọi nhà cung cấp, nhiều nhất `max_concurrency` nhà cùng lúc."""
    semaphore = asyncio.Semaphore(max_concurrency)
    async with asyncio.TaskGroup() as tg:
        tasks = [
            tg.create_task(sync_supplier(client, name, semaphore, calls), name=name)
            for name in names
        ]
    # Ra khỏi TaskGroup nghĩa là mọi task đã xong. Thứ tự giữ nguyên như `names`.
    return [task.result() for task in tasks]


# --- Báo cáo -----------------------------------------------------------------


def stock_by_brand(results: Iterable[SupplierResult]) -> Counter[str]:
    """Cộng tồn kho theo hãng, chỉ tính nhà cung cấp ok."""
    totals: Counter[str] = Counter()
    for result in results:
        if result.ok:
            for item in result.items:
                totals[item.brand] += item.stock
    return totals


def print_report(results: Sequence[SupplierResult], total_seconds: float) -> None:
    # f"{x:<12}" canh trái trong 12 ô, f"{x:>6}" canh phải trong 6 ô.
    print(f"{'Nhà cung cấp':<14}{'Item':>6}{'Request':>9}{'Thời gian':>11}  Trạng thái")
    for r in results:
        status = "ok" if r.ok else f"LỖI: {r.error}"
        print(f"{r.name:<14}{len(r.items):>6}{r.requests:>9}{r.elapsed:>10.2f}s  {status}")

    print("\nTồn kho theo hãng (chỉ nhà cung cấp ok):")
    for brand, stock in stock_by_brand(results).most_common():
        print(f"  {brand:<12}{stock:>8,}")

    print(f"\nTổng thời gian: {total_seconds:.2f}s")


# --- CLI ---------------------------------------------------------------------


def positive_int(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"phải >= 1: {value}")
    return value


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Đồng bộ tồn kho từ các nhà cung cấp.")
    parser.add_argument("--max-concurrency", type=positive_int, default=3)
    parser.add_argument("--seed", type=int, default=42, help="đổi số này để đổi kiểu lỗi")
    parser.add_argument("--blocking", action="store_true", help="thí nghiệm: chặn event loop")
    return parser.parse_args(argv)


async def run(max_concurrency: int, seed: int, blocking: bool) -> None:
    api = FakeSupplierAPI(seed=seed, blocking=blocking)
    start = time.perf_counter()
    async with httpx.AsyncClient(transport=api.transport) as client:
        results = await sync_all(client, api.profiles, api.calls, max_concurrency)
    print_report(results, time.perf_counter() - start)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        # asyncio.run: cây cầu từ code thường sang code async. Chỉ gọi một lần, ở đây.
        asyncio.run(run(args.max_concurrency, args.seed, args.blocking))
    except KeyboardInterrupt:
        # Lúc này asyncio.run đã hủy và dọn mọi task, chỉ còn việc báo một câu.
        print("\nĐã dừng (Ctrl+C).", file=sys.stderr)
        return 130  # quy ước của Linux: 128 + 2 (SIGINT)
    return 0


if __name__ == "__main__":
    sys.exit(main())