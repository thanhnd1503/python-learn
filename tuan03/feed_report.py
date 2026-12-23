import argparse
import csv
import resource
import sys
import time
from collections import Counter
from collections.abc import Generator, Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from itertools import chain, islice
from pathlib import Path
from types import TracebackType
from typing import Self

COLUMNS = ("sku", "model", "brand", "price", "stock", "updated_at")
MAX_SHOWN_ERRORS = 10

class FeedError(Exception):
    pass

class InvalidRowError(FeedError):
    def __init__(self, line_no: int, reason: str) -> None:
        super().__init__(line_no, reason)
        self.line_no = line_no
        self.reason = reason

    def __str__(self) -> str:
        return f"dòng {self.line_no}: {self.reason}"


@dataclass(frozen=True, slots=True)
class FeedRow:
    sku: str
    model: str
    brand: str
    price: int
    stock: int
    updated_at: date

def _to_int(text: str) -> int:
    if "_" in text or not text.isascii():
        raise ValueError(f"không phải số nguyên thập phân: {text!r}")
    return int(text)


def _parse_int(line_no: int, name: str, text: str) -> int:
    try:
        return _to_int(text)
    except ValueError as exc:
        raise InvalidRowError(line_no, f"{name} không phải số nguyên: {text!r}") from exc


def parse_row(line_no: int, cells: Sequence[str]) -> FeedRow:
    if len(cells) != len(COLUMNS):
        raise InvalidRowError(line_no, f"cần {len(COLUMNS)} cột, có {len(cells)}")

    sku, model, brand, price_text, stock_text, date_text = (c.strip() for c in cells)

    for name, value in (("sku", sku), ("model", model), ("brand", brand)):
        if not value:
            raise InvalidRowError(line_no, f"{name} bị rỗng")
        if "\ufffd" in value:
            raise InvalidRowError(line_no, f"{name} có ký tự không phải UTF-8: {value!r}")

    price = _parse_int(line_no, "price", price_text)
    if price <= 0:
        raise InvalidRowError(line_no, f"price phải > 0: {price}")

    stock = _parse_int(line_no, "stock", stock_text)
    if stock < 0:
        raise InvalidRowError(line_no, f"stock phải >= 0: {stock}")

    try:
        updated_at = date.fromisoformat(date_text)
    except ValueError as exc:
        raise InvalidRowError(
            line_no, f"updated_at không phải ngày ISO hợp lệ: {date_text!r}"
        ) from exc

    return FeedRow(sku, model, brand, price, stock, updated_at)

def _check_header(header: Sequence[str] | None) -> None:
    if header is None:
        raise FeedError("file rỗng")
    names = tuple(cell.strip() for cell in header)
    if names != COLUMNS:
        raise FeedError(f"header sai: cần {','.join(COLUMNS)}, có {','.join(names)}")


def iter_feed(path: Path) -> Iterator[FeedRow | InvalidRowError]:
    with path.open(encoding="utf-8-sig", errors="replace", newline="") as file:
        reader = csv.reader(file)
        _check_header(next(reader, None))

        while True:
            item: FeedRow | InvalidRowError
            try:
                cells = next(reader)
                if not cells:  
                    continue
                item = parse_row(reader.line_num, cells)
            except StopIteration:
                return
            except csv.Error as exc:
                item = InvalidRowError(reader.line_num, f"CSV hỏng: {exc}")
                item.__cause__ = exc
            except InvalidRowError as err:
                item = err
            yield item

def export_errors(
    items: Iterable[FeedRow | InvalidRowError], path: Path
) -> Iterator[FeedRow | InvalidRowError]:
    items = iter(items)
    first = list(islice(items, 1))
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("line_no", "reason"))
        for item in chain(first, items):
            if isinstance(item, InvalidRowError):
                writer.writerow((item.line_no, item.reason))
            yield item

@dataclass(slots=True)
class FeedReport:
    valid_count: int = 0
    error_count: int = 0
    stock_by_brand: Counter[str] = field(default_factory=Counter)
    first_errors: list[InvalidRowError] = field(default_factory=list)


def summarize(items: Iterable[FeedRow | InvalidRowError]) -> FeedReport:
    report = FeedReport()
    for item in items:
        if isinstance(item, InvalidRowError):
            report.error_count += 1
            if len(report.first_errors) < MAX_SHOWN_ERRORS:
                report.first_errors.append(item)
        else:
            report.valid_count += 1
            report.stock_by_brand[item.brand] += item.stock
    return report


@contextmanager
def timer(label: str) -> Generator[None]:
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"{label}: {time.perf_counter() - start:.2f}s")



class Timer:
    def __init__(self, label: str) -> None:
        self.label = label
        self.elapsed = 0.0
        self._start = 0.0

    def __enter__(self) -> Self:
        self._start = time.perf_counter()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:  
        self.elapsed = time.perf_counter() - self._start
        print(f"{self.label}: {self.elapsed:.2f}s")

def peak_memory_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def print_report(report: FeedReport) -> None:
    print(f"Dòng hợp lệ: {report.valid_count:,}")
    print(f"Dòng lỗi: {report.error_count:,}")

    print("\nTồn kho theo hãng:")
    for brand, stock in report.stock_by_brand.most_common():
        print(f"  {brand:<20} {stock:>15,}")

    if report.first_errors:
        print(f"\n{len(report.first_errors)} lỗi đầu tiên:")
        for error in report.first_errors:
            print(f"  {error}")
    print()


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Báo cáo tồn kho từ feed CSV.")
    parser.add_argument("feed", type=Path, help="file CSV của nhà cung cấp")
    parser.add_argument("--errors-out", type=Path, help="ghi toàn bộ dòng lỗi ra file CSV này")
    args = parser.parse_args(argv)
    if args.errors_out and args.errors_out.resolve() == args.feed.resolve():
        parser.error("--errors-out trùng với file nguồn, sẽ ghi đè mất dữ liệu")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        with timer("Thời gian chạy"):
            items = iter_feed(args.feed)
            if args.errors_out:
                items = export_errors(items, args.errors_out)
            report = summarize(items)
            print_report(report)
    except FileNotFoundError as exc:
        print(f"Lỗi: không tìm thấy {exc.filename}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Lỗi: không đọc/ghi được {exc.filename}: {exc.strerror}", file=sys.stderr)
        return 1
    except FeedError as exc:
        print(f"Lỗi: {args.feed}: {exc}", file=sys.stderr)
        return 1

    print(f"Bộ nhớ tối đa: {peak_memory_mb():.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())