"""Sinh file feed tồn kho giả lập của nhà cung cấp, có lẫn dòng lỗi.

Chạy: uv run python tuan03/scripts/gen_feed.py [số_dòng]   (mặc định 1_000_000)
Kết quả: tuan03/data/supplier_feed.csv
"""

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

MODELS = {
    "VinFast": ["VF3", "VF5", "VF6", "VF7", "VF8", "VF9"],
    "Toyota": ["Vios", "Camry", "Corolla Cross", "Fortuner"],
    "Honda": ["City", "Civic", "CR-V", "HR-V"],
    "Hyundai": ["Accent", "Creta", "Tucson", "Santa Fe"],
    "Kia": ["Morning", "Seltos", "Sonet", "Carnival"],
}
HEADER = ["sku", "model", "brand", "price", "stock", "updated_at"]


def good_row(index: int, rng: random.Random) -> list[str]:
    brand = rng.choice(list(MODELS))
    model = rng.choice(MODELS[brand])
    price = rng.randrange(300, 3000) * 1_000_000
    stock = rng.randrange(0, 50)
    updated = date(2026, 12, 1) + timedelta(days=rng.randrange(0, 23))
    return [f"SKU{index:08d}", model, brand, str(price), str(stock), updated.isoformat()]


def corrupt(row: list[str], rng: random.Random) -> list[str]:
    kind = rng.randrange(6)
    if kind == 0:
        row[4] = rng.choice(["năm", "5.5", ""])  # stock không phải số nguyên
    elif kind == 1:
        row[3] = str(-int(row[3]))  # giá âm
    elif kind == 2:
        row[4] = "-3"  # tồn kho âm
    elif kind == 3:
        row[1] = ""  # thiếu model
    elif kind == 4:
        row[5] = rng.choice(["2026-13-01", "23/12/2026", "hôm qua"])  # ngày sai định dạng
    else:
        row = row[:4]  # thiếu cột
    return row


def main() -> None:
    total = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000
    rng = random.Random(42)
    out = Path(__file__).resolve().parent.parent / "data" / "supplier_feed.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        for index in range(1, total + 1):
            row = good_row(index, rng)
            if rng.random() < 0.003:
                row = corrupt(row, rng)
            writer.writerow(row)
    print(f"Đã sinh {total:,} dòng → {out}")


if __name__ == "__main__":
    main()
