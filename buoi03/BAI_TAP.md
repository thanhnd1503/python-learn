# Buổi 3 · Phần 1: Class trong Python (so với TypeScript)

## So sánh nhanh

```typescript
// TypeScript
class Car {
  constructor(public model: string, private price: number) {}

  priceWithVat(vat = 0.1): number {
    return this.price * (1 + vat);
  }
}
const c = new Car("VF8", 1000);
```

```python
# Python
class Car:
    def __init__(self, model: str, price: int) -> None:
        self.model = model
        self._price = price          # dấu _ = "private" theo quy ước

    def price_with_vat(self, vat: float = 0.1) -> float:
        return self._price * (1 + vat)

c = Car("VF8", 1000)                 # không có từ khóa new
```

| TypeScript | Python | Ghi chú |
|---|---|---|
| `constructor(...)` | `def __init__(self, ...)` | |
| `this` (tự có sẵn) | `self` (phải khai báo là tham số đầu tiên của mọi method) | Hay quên nhất |
| `new Car(...)` | `Car(...)` | |
| `private price` | `self._price` | Chỉ là quy ước, Python không chặn truy cập |
| Khai báo field ở đầu class | Gán `self.x = ...` trong `__init__` | Field sinh ra khi gán |
| `toString()` | `__repr__` / `__str__` | Quyết định cách `print()` hiển thị object |

## Bài 1: Class `Car`

Tạo file `buoi03/bai1_class.py`, điền các chỗ `???`:

```python
class Car:
    def __init__(???, model: str, price: int, stock: int = 0) -> None:
        self.model = model
        self._price = price
        self.stock = ???

    def price_with_vat(self, vat: float = 0.1) -> float:
        return ???

    def sell(self, quantity: int) -> None:
        # Nếu không đủ hàng → raise ValueError("Không đủ hàng")
        # Nếu đủ → trừ stock
        ???

    def __repr__(self) -> str:
        return f"Car(model={???}, stock={???})"


vf8 = Car("VF8", 1000, stock=5)
print(vf8)                      # Car(model='VF8', stock=5)
print(vf8.price_with_vat())     # 1100.0
vf8.sell(2)
print(vf8.stock)                # 3
vf8.sell(10)                    # phải ra ValueError
```

Gợi ý:
- Trong `__repr__`, để có dấu nháy quanh `'VF8'`, dùng `{self.model!r}`.
- Trong `sell`, kiểm tra lỗi trước rồi raise sớm (guard clause như bên TS).

## ĐOÁN trước khi chạy (sau khi xong Bài 1)

```python
a = Car("VF8", 1000, stock=5)
b = a
b.sell(1)
print(a.stock)      # (A) ?

c = Car("VF8", 1000, stock=5)
print(a == c)       # (B) ?
```

Ghi đáp án (A), (B) kèm một câu giải thích trước khi chạy.

## Tiếp theo
Bài 2: `dataclass`, Python tự viết `__init__`, `__repr__`, `__eq__` (câu B sẽ cho kết quả khác).
