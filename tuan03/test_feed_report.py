import csv
import time
import tracemalloc
from collections.abc import Callable, Iterable
from contextlib import AbstractContextManager
from datetime import date
from pathlib import Path

import pytest

from feed_report import (
    FeedError,
    FeedRow,
    InvalidRowError,
    Timer,
    export_errors,
    iter_feed,
    main,
    parse_row,
    summarize,
    timer,
)

Item = FeedRow | InvalidRowError
WriteFeed = Callable[[str | bytes], Path]
MakeTimer = Callable[[str], AbstractContextManager[object]]

GOOD = ["A1", "X3", "BMW", "100", "5", "2026-12-23"]


def with_cell(index: int, value: str) -> list[str]:
    cells = GOOD.copy()
    cells[index] = value
    return cells


def test_valid_row_has_correct_types() -> None:
    assert parse_row(2, GOOD) == FeedRow("A1", "X3", "BMW", 100, 5, date(2026, 12, 23))


def test_surrounding_spaces_are_stripped() -> None:
    assert parse_row(2, [f" {c} " for c in GOOD]) == parse_row(2, GOOD)


def test_zero_stock_is_valid() -> None:
    assert parse_row(2, with_cell(4, "0")).stock == 0


@pytest.mark.parametrize(
    ("cells", "reason"),
    [
        (GOOD[:5], "cần 6 cột, có 5"),
        ([*GOOD, "thừa"], "cần 6 cột, có 7"),
        (with_cell(0, ""), "sku bị rỗng"),
        (with_cell(1, "  "), "model bị rỗng"),
        (with_cell(2, ""), "brand bị rỗng"),
        (with_cell(3, "0"), "price phải > 0: 0"),
        (with_cell(4, "-1"), "stock phải >= 0: -1"),
    ],
)
def test_rule_violation(cells: list[str], reason: str) -> None:
    with pytest.raises(InvalidRowError) as info:
        parse_row(7, cells)
    assert info.value.line_no == 7
    assert info.value.reason == reason


@pytest.mark.parametrize(
    ("cells", "reason"),
    [
        (with_cell(3, "12.5"), "price không phải số nguyên: '12.5'"),
        (with_cell(3, "1_000"), "price không phải số nguyên: '1_000'"),
        (with_cell(4, "năm"), "stock không phải số nguyên: 'năm'"),
        (with_cell(4, ""), "stock không phải số nguyên: ''"),
        (with_cell(5, "2026-02-30"), "updated_at không phải ngày ISO hợp lệ: '2026-02-30'"),
        (with_cell(5, "23/12/2026"), "updated_at không phải ngày ISO hợp lệ: '23/12/2026'"),
    ],
)
def test_parse_error_is_chained(cells: list[str], reason: str) -> None:
    with pytest.raises(InvalidRowError) as info:
        parse_row(7, cells)
    assert info.value.reason == reason
    assert isinstance(info.value.__cause__, ValueError)


HEADER = "sku,model,brand,price,stock,updated_at\n"
ROW = "A1,X3,BMW,100,5,2026-12-23\n"


@pytest.fixture
def feed(tmp_path: Path) -> WriteFeed:
    def write(content: str | bytes) -> Path:
        path = tmp_path / "feed.csv"
        path.write_bytes(content.encode() if isinstance(content, str) else content)
        return path

    return write


def errors(items: Iterable[Item]) -> list[tuple[int, str]]:
    return [(i.line_no, i.reason) for i in items if isinstance(i, InvalidRowError)]


def test_bad_row_does_not_stop_reading(feed: WriteFeed) -> None:
    items = list(iter_feed(feed(HEADER + ROW + "A2,X3,BMW,100,năm,2026-12-23\n" + ROW)))
    assert [type(i) for i in items] == [FeedRow, InvalidRowError, FeedRow]
    assert errors(items) == [(3, "stock không phải số nguyên: 'năm'")]


def test_blank_lines_are_skipped_but_still_counted(feed: WriteFeed) -> None:
    items = list(iter_feed(feed(HEADER + "\n" + ROW + "\nA1,X3\n")))
    assert len(items) == 2
    assert errors(items) == [(5, "cần 6 cột, có 2")]


def test_bom_is_ignored(feed: WriteFeed) -> None:
    assert len(list(iter_feed(feed(b"\xef\xbb\xbf" + (HEADER + ROW).encode())))) == 1


def test_non_utf8_row_is_reported(feed: WriteFeed) -> None:
    bad = b"A2,X3,Citro\xebn,100,5,2026-12-23\n"
    items = list(iter_feed(feed(HEADER.encode() + bad + ROW.encode())))
    assert [type(i) for i in items] == [InvalidRowError, FeedRow]


def test_broken_csv_is_reported_and_reading_continues(feed: WriteFeed) -> None:
    huge = "x" * 200_000  # vượt csv.field_size_limit()
    items = list(iter_feed(feed(HEADER + huge + "\n" + ROW)))
    assert [type(i) for i in items] == [InvalidRowError, FeedRow]
    first = items[0]
    assert isinstance(first, InvalidRowError)
    assert first.line_no == 2


@pytest.mark.parametrize("content", ["", "sku,model\n", ROW])
def test_bad_file_raises_feed_error(feed: WriteFeed, content: str) -> None:
    with pytest.raises(FeedError):
        next(iter_feed(feed(content)))


def test_missing_file_raises_only_on_first_next(tmp_path: Path) -> None:
    items = iter_feed(tmp_path / "missing.csv")  # chưa mở file nên chưa lỗi
    with pytest.raises(FileNotFoundError):
        next(items)


def test_memory_does_not_grow_with_file_size(feed: WriteFeed) -> None:
    path = feed(HEADER + ROW * 50_000)
    tracemalloc.start()
    try:
        count = sum(1 for _ in iter_feed(path))
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert count == 50_000
    assert peak < 1_000_000


def row(brand: str, stock: int) -> FeedRow:
    return FeedRow("A1", "X3", brand, 100, stock, date(2026, 12, 23))


def test_summarize_counts_and_sorts_by_stock() -> None:
    report = summarize(
        [row("BMW", 5), InvalidRowError(3, "x"), row("Kia", 20), row("BMW", 7), row("Audi", 0)]
    )
    assert (report.valid_count, report.error_count) == (4, 1)
    assert report.stock_by_brand.most_common() == [("Kia", 20), ("BMW", 12), ("Audi", 0)]


def test_summarize_keeps_only_first_ten_errors() -> None:
    report = summarize(InvalidRowError(n, "x") for n in range(2, 102))
    assert report.error_count == 100
    assert [e.line_no for e in report.first_errors] == list(range(2, 12))


def test_summarize_empty_feed() -> None:
    report = summarize([])
    assert (report.valid_count, report.error_count) == (0, 0)


def test_export_errors_writes_errors_and_passes_everything_through(tmp_path: Path) -> None:
    out = tmp_path / "errors.csv"
    items: list[Item] = [row("BMW", 5), InvalidRowError(3, "cần 6 cột, có 2"), row("Kia", 1)]
    assert list(export_errors(items, out)) == items
    with out.open(encoding="utf-8-sig", newline="") as file:
        assert list(csv.reader(file)) == [["line_no", "reason"], ["3", "cần 6 cột, có 2"]]


def test_export_errors_keeps_old_file_when_source_is_missing(tmp_path: Path) -> None:
    out = tmp_path / "errors.csv"
    out.write_text("cũ", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        list(export_errors(iter_feed(tmp_path / "missing.csv"), out))
    assert out.read_text(encoding="utf-8") == "cũ"


@pytest.mark.parametrize("make", [timer, Timer])
def test_timer_prints_label_and_seconds(
    make: MakeTimer, capsys: pytest.CaptureFixture[str]
) -> None:
    with make("Đọc file"):
        pass
    assert capsys.readouterr().out == "Đọc file: 0.00s\n"


@pytest.mark.parametrize("make", [timer, Timer])
def test_timer_prints_but_does_not_swallow_exception(
    make: MakeTimer, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(ZeroDivisionError), make("Lỗi"):
        raise ZeroDivisionError
    assert capsys.readouterr().out.startswith("Lỗi: ")


def test_timer_class_exposes_elapsed_and_is_reusable() -> None:
    t = Timer("x")
    with t:
        time.sleep(0.02)
    assert t.elapsed >= 0.015
    with t:
        pass
    assert t.elapsed < 0.015


def test_cli_prints_report(
    feed: WriteFeed, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "errors.csv"
    path = feed(HEADER + ROW + "A2,X3,Kia,100,9,2026-12-23\n" + "A3,X3\n")
    assert main([str(path), "--errors-out", str(out)]) == 0
    text = capsys.readouterr().out
    assert "Dòng hợp lệ: 2" in text
    assert "Dòng lỗi: 1" in text
    assert text.index("Kia") < text.index("BMW")
    assert "dòng 4: cần 6 cột, có 2" in text
    assert "Thời gian chạy: " in text
    assert "Bộ nhớ tối đa: " in text
    assert out.exists()


def test_cli_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "missing.csv")]) == 1
    assert "không tìm thấy" in capsys.readouterr().err


def test_cli_directory_instead_of_file(tmp_path: Path) -> None:
    assert main([str(tmp_path)]) == 1


def test_cli_wrong_header(feed: WriteFeed, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(feed("a,b\n"))]) == 1
    assert "header sai" in capsys.readouterr().err


def test_cli_refuses_to_overwrite_source(feed: WriteFeed) -> None:
    path = feed(HEADER + ROW)
    with pytest.raises(SystemExit) as info:
        main([str(path), "--errors-out", str(path)])
    assert info.value.code == 2
    assert path.read_text() == HEADER + ROW