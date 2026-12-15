# Bước 1: import Car từ module models trong cùng package
from .models import Car


def total_stock(cars: list[Car]) -> int:
    return sum(car.stock for car in cars)


def find_by_brand(cars: list[Car], brand: str) -> list[Car]:
    return [car for car in cars if car.brand == brand]
