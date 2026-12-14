"""Buổi 3 · Bài 1: class Car. Chạy: uv run python buoi03/bai1_class.py"""


class Car:
    def __init__(self, model: str, price: int, stock: int = 0) -> None:
        self.model = model
        self._price = price
        self.stock = stock

    def price_with_vat(self, vat: float = 0.1) -> float:
        return self._price * (1 + vat)

    def sell(self, quantity: int) -> None:
        # Nếu không đủ hàng → raise ValueError("Không đủ hàng")
        # Nếu đủ → trừ stock
        if quantity > self.stock:
            raise ValueError("Không đủ hàng")
        self.stock -= quantity

    def __repr__(self) -> str:
        return f"Car(model={self.model!r}, stock={self.stock})"


vf8 = Car("VF8", 1000, stock=5)
print(vf8)  # mong đợi: Car(model='VF8', stock=5)
print(vf8.price_with_vat())  # mong đợi: 1100.0
vf8.sell(2)
print(vf8.stock)  # mong đợi: 3
vf8.sell(10)  # mong đợi: ValueError
