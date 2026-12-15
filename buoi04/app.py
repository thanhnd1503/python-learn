# Bước 3: import Car, total_stock, find_by_brand từ package dealership
from dealership import Car, total_stock, find_by_brand


def main() -> None:
    cars = [
        Car("VF8", "VinFast", 1000, stock=5),
        Car("VF9", "VinFast", 1500, stock=2),
        Car("Camry", "Toyota", 1200, stock=5),
    ]
    print(f"Tổng tồn kho: {total_stock(cars)}")
    print(find_by_brand(cars, "VinFast"))


if __name__ == "__main__":
    main()
