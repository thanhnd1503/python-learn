from dataclasses import dataclass


@dataclass
class Car:
    model: str
    brand: str
    price: int
    stock: int = 0
