from pathlib import Path

from dealership import find_by_brand, load_cars, total_stock

# Bước 3: đường dẫn tới cars.csv, nằm cùng thư mục với app.py
CSV_PATH = Path(__file__).parent / "cars.csv"


def main() -> None:
    cars = load_cars(CSV_PATH)
    print(f"Số mẫu xe: {len(cars)}")
    print(f"Tổng tồn kho: {total_stock(cars)}")
    print(find_by_brand(cars, "VinFast"))


if __name__ == "__main__":
    main()
