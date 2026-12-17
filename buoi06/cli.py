import argparse
from pathlib import Path

from dealership import Car, find_by_brand, load_cars

CSV_PATH = Path(__file__).parent / "cars.csv"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Tra cứu tồn kho xe")
    # Bước 1: khai báo --brand và --min-stock (giống doan_argparse.py)
    parser.add_argument("--brand", type=str, help="Tên hãng xe")
    parser.add_argument("--min-stock", type=int, default=0, help="Tồn kho tối thiểu")
    return parser.parse_args()


def filter_cars(cars: list[Car], brand: str | None, min_stock: int) -> list[Car]:
    # Bước 2a: nếu có brand thì chỉ giữ xe của hãng đó (dùng find_by_brand)
    if brand is not None:
        cars = find_by_brand(cars, brand)
    # Bước 2b: chỉ giữ xe có stock >= min_stock (list comprehension)
    return [car for car in cars if car.stock >= min_stock]


def main() -> None:
    args = parse_args()
    cars = load_cars(CSV_PATH)
    # Bước 3: gọi filter_cars với các giá trị lấy từ args
    result = filter_cars(cars, args.brand, args.min_stock)
    for car in result:
        print(f"{car.brand} {car.model} - giá {car.price} - tồn {car.stock}")
    print(f"Tìm thấy {len(result)} mẫu xe")


if __name__ == "__main__":
    main()
