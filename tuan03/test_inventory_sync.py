import asyncio
from collections import Counter
from collections.abc import Callable, Coroutine
from typing import Any

import httpx
import pytest

import inventory_sync
from inventory_sync import (
    InventoryItem,
    PermanentError,
    SupplierResult,
    TransientError,
    fetch_all,
    fetch_page,
    retry,
    stock_by_brand,
    sync_all,
)

SyncHandler = Callable[[httpx.Request], httpx.Response]
AsyncHandler = Callable[[httpx.Request], Coroutine[None, None, httpx.Response]]

# --- Đồ dùng chung -------------------------------------------------------------


@pytest.fixture
def delays(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """Cho @retry ngủ giả; trả về list ghi lại độ trễ của từng lần chờ."""
    recorded: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        recorded.append(seconds)

    monkeypatch.setattr(inventory_sync, "_sleep", fake_sleep)
    return recorded


def make_client(handler: SyncHandler | AsyncHandler) -> httpx.AsyncClient:
    """Client nói chuyện với server giả là `handler`."""
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def raw_item(sku: str, brand: str = "Toyota", stock: int = 1) -> dict[str, Any]:
    """Một mặt hàng dạng JSON thô, như nhà cung cấp trả về."""
    return {"sku": sku, "brand": brand, "model": "M1", "price": 100, "stock": stock}


def page_response(*items: dict[str, Any], next_page: int | None = None) -> httpx.Response:
    """Response 200 chứa một trang tồn kho."""
    return httpx.Response(200, json={"items": list(items), "next_page": next_page})


async def hang_forever() -> httpx.Response:
    """Giả lập server treo: chờ một Event không bao giờ được bật."""
    await asyncio.Event().wait()
    raise AssertionError("không bao giờ tới đây")


# --- @retry --------------------------------------------------------------------


async def test_retry_success_calls_once(delays: list[float]) -> None:
    calls = 0

    @retry(attempts=5, base_delay=1.0, retry_on=(TransientError,))
    async def succeed() -> str:
        nonlocal calls
        calls += 1
        return "ok"

    assert await succeed() == "ok"
    assert calls == 1
    assert delays == []


async def test_retry_recovers_after_two_transient_errors(delays: list[float]) -> None:
    calls = 0

    @retry(attempts=5, base_delay=1.0, retry_on=(TransientError,))
    async def flaky() -> str:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise TransientError(f"lần {calls}")
        return "ok"

    assert await flaky() == "ok"
    assert calls == 3
    assert len(delays) == 2


async def test_retry_exhausted_raises_the_last_error(delays: list[float]) -> None:
    errors = [TransientError(f"lần {i}") for i in range(3)]
    remaining = iter(errors)

    @retry(attempts=3, base_delay=1.0, retry_on=(TransientError,))
    async def always_fail() -> None:
        raise next(remaining)

    with pytest.raises(TransientError) as info:
        await always_fail()
    assert info.value is errors[-1]
    assert len(delays) == 2  # không chờ thêm sau lần thử cuối


async def test_retry_ignores_other_errors(delays: list[float]) -> None:
    calls = 0

    @retry(attempts=5, base_delay=1.0, retry_on=(TransientError,))
    async def broken() -> None:
        nonlocal calls
        calls += 1
        raise PermanentError("hỏng hẳn")

    with pytest.raises(PermanentError):
        await broken()
    assert calls == 1
    assert delays == []


async def test_retry_backoff_doubles_within_jitter(delays: list[float]) -> None:
    @retry(attempts=5, base_delay=1.0, retry_on=(TransientError,))
    async def always_fail() -> None:
        raise TransientError("lỗi")

    with pytest.raises(TransientError):
        await always_fail()

    assert len(delays) == 4
    for delay, backoff in zip(delays, [1.0, 2.0, 4.0, 8.0], strict=True):
        assert backoff * 0.5 <= delay <= backoff


async def test_retry_does_not_retry_cancellation(delays: list[float]) -> None:
    calls = 0
    started = asyncio.Event()

    @retry(attempts=5, base_delay=1.0, retry_on=(TransientError,))
    async def hang() -> None:
        nonlocal calls
        calls += 1
        started.set()
        if calls == 1:  # nếu lỡ bị gọi lại thì xong ngay, để test đỏ chứ không treo
            await hang_forever()

    task = asyncio.create_task(hang())
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert calls == 1


# --- fetch_page ----------------------------------------------------------------


async def test_fetch_page_parses_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return page_response(raw_item("A1", stock=7), next_page=2)

    async with make_client(handler) as client:
        page = await fetch_page(client, "toyota-hn", 1)

    assert page.items == [InventoryItem("A1", "Toyota", "M1", 100, 7)]
    assert page.next_page == 2


async def test_fetch_page_503_is_transient(delays: list[float]) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(503)

    async with make_client(handler) as client:
        with pytest.raises(TransientError, match="503"):
            await fetch_page(client, "vinfast", 1)
    assert len(requests) == inventory_sync.ATTEMPTS


async def test_fetch_page_connection_error_is_transient(delays: list[float]) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        raise httpx.ConnectError("mất kết nối", request=request)

    async with make_client(handler) as client:
        with pytest.raises(TransientError, match="mất kết nối"):
            await fetch_page(client, "vinfast", 1)
    assert len(requests) == inventory_sync.ATTEMPTS


@pytest.mark.parametrize(
    "response",
    [
        pytest.param(httpx.Response(404), id="404"),
        pytest.param(httpx.Response(200, text="<html>"), id="không phải JSON"),
        pytest.param(httpx.Response(200, json=[]), id="JSON không phải object"),
        pytest.param(httpx.Response(200, json={"items": []}), id="thiếu next_page"),
        pytest.param(
            httpx.Response(200, json={"items": [{"sku": "A1"}], "next_page": None}),
            id="item thiếu trường",
        ),
        pytest.param(
            httpx.Response(
                200, json={"items": [raw_item("A1") | {"price": "rẻ"}], "next_page": None}
            ),
            id="price không phải số",
        ),
    ],
)
async def test_fetch_page_permanent_error_sends_one_request(
    response: httpx.Response, delays: list[float]
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return response

    async with make_client(handler) as client:
        with pytest.raises(PermanentError):
            await fetch_page(client, "toyota-hn", 1)
    assert len(requests) == 1


async def test_fetch_page_hanging_request_times_out(
    monkeypatch: pytest.MonkeyPatch, delays: list[float]
) -> None:
    monkeypatch.setattr(inventory_sync, "REQUEST_TIMEOUT", 0.01)

    async def handler(request: httpx.Request) -> httpx.Response:
        return await hang_forever()

    async with make_client(handler) as client:
        with pytest.raises(TransientError, match="không trả lời"):
            await fetch_page(client, "mazda-hp", 1)


# --- fetch_all -----------------------------------------------------------------


async def test_fetch_all_follows_next_page() -> None:
    # Trang 1 trỏ thẳng tới 3: code phải theo next_page, không được tự cộng 1.
    pages = {
        "1": page_response(raw_item("A1"), next_page=3),
        "3": page_response(raw_item("A3")),
    }
    visited: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        page = request.url.params["page"]
        visited.append(page)
        return pages[page]

    async with make_client(handler) as client:
        items = await fetch_all(client, "toyota-hn")

    assert visited == ["1", "3"]
    assert [item.sku for item in items] == ["A1", "A3"]


async def test_fetch_all_fails_when_one_page_fails() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params["page"] == "1":
            return page_response(raw_item("A1"), next_page=2)
        return httpx.Response(404)

    async with make_client(handler) as client:
        with pytest.raises(PermanentError, match="trang 2"):
            await fetch_all(client, "toyota-hn")


# --- sync_all ------------------------------------------------------------------


async def test_sync_all_isolates_failure_and_keeps_order() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        name = request.url.host.split(".")[0]
        if name == "bad":
            return httpx.Response(404)
        if name == "slow":  # đứng đầu danh sách nhưng xong sau cùng
            await asyncio.sleep(0.02)
        return page_response(raw_item(name))

    async with make_client(handler) as client:
        results = await sync_all(client, ["slow", "bad", "fast"], Counter())

    assert [(r.name, r.ok, len(r.items)) for r in results] == [
        ("slow", True, 1),
        ("bad", False, 0),
        ("fast", True, 1),
    ]


async def test_sync_all_respects_max_concurrency() -> None:
    running = 0
    peak = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal running, peak
        running += 1
        peak = max(peak, running)
        await asyncio.sleep(0.01)  # nhường quyền để request khác kịp vào
        running -= 1
        return page_response()

    async with make_client(handler) as client:
        await sync_all(client, ["a", "b", "c", "d", "e"], Counter(), max_concurrency=2)

    assert peak == 2  # không phải <= 2: chạy tuần tự (peak 1) cũng là sai


async def test_sync_all_reports_deadline_as_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(inventory_sync, "SUPPLIER_DEADLINE", 0.05)

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host.startswith("hang."):
            return await hang_forever()
        return page_response(raw_item("A1"))

    async with make_client(handler) as client:
        hang, fine = await sync_all(client, ["hang", "fine"], Counter())

    assert hang.error is not None
    assert hang.error.startswith("timeout: quá deadline")
    assert hang.items == []
    assert fine.ok


# --- stock_by_brand ------------------------------------------------------------


def test_stock_by_brand_only_counts_ok_suppliers() -> None:
    def result(name: str, brand: str, stock: int, error: str | None = None) -> SupplierResult:
        items = [InventoryItem("A1", brand, "M1", 100, stock)]
        return SupplierResult(name, items, error, requests=1, elapsed=0.1)

    results = [
        result("a", "Toyota", 5),
        result("b", "Toyota", 3),
        result("c", "Kia", 2),
        result("d", "Toyota", 100, error="HTTP 500"),  # có items nhưng không được tính
    ]
    assert stock_by_brand(results) == {"Toyota": 8, "Kia": 2}
