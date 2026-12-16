import csv
from pathlib import Path

from .models import Car


def load_cars(csv_path: Path) -> list[Car]:
    cars: list[Car] = []
    with open(csv_path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            # Bước 1: tạo Car từ row (dict toàn chuỗi), nhớ đổi price và stock sang int
            car = Car(
                model=row["model"],
                brand=row["brand"],
                price=int(row["price"]),
                stock=int(row["stock"]),
            )
            cars.append(car)
    return cars
