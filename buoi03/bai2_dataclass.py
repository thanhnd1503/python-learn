"""Buổi 3 · Bài 2: dataclass. Chạy: uv run python buoi03/bai2_dataclass.py"""

from dataclasses import dataclass, field


# Bước 1: biến class thường thành dataclass — khai báo field ở đầu class (giống interface/DTO TS)
@dataclass
class Car:
    model: str
    price: int
    stock: int = 0  # mặc định 0
    options: list[str] = field(default_factory=list)

    # Không cần viết __init__, __repr__, __eq__ — Python tự sinh!

    def sell(self, quantity: int) -> None:
        if quantity > self.stock:
            raise ValueError("Không đủ hàng")
        self.stock -= quantity


# Bước 2: ĐOÁN trước khi chạy — ghi dự đoán + lý do vào comment rồi mới chạy
a = Car("VF8", 1000, stock=5)
c = Car("VF8", 1000, stock=5)
print(a)  # (C) dự đoán: ???
print(a == c)  # (D) dự đoán: ???
print(a is c)  # (E) dự đoán: ???

c.sell(1)
print(a == c)  # (F) dự đoán: ???
a = Car("VF8", 1000)
b = Car("VF9", 1500)
a.options.append("Camera 360")

print(b.options)