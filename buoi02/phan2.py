"""Buổi 2 · Phần 2: function. Chạy: uv run buoi02/phan2.py"""


# Bài 1: tham số mặc định + keyword argument
def final_price(price: int, discount: int = 0, vat: float = 0.1) -> float:
    total = price - discount
    return total + (total * vat)


print("Bài 1a:", final_price(1000))  # mong đợi: 1100.0
print("Bài 1b:", final_price(1000, 100))  # mong đợi: 990.0
# TODO 1c: gọi final_price với giá 1000, KHÔNG giảm giá, VAT 8% — chỉ truyền 2 đối số
print("Bài 1c:", final_price(1000, vat=0.08))  # mong đợi: 1080.0


# Bài 2: ĐOÁN trước khi chạy — viết dự đoán vào comment, rồi mới bỏ comment 2 dòng print
def add_option(option: str, options: list[str] | None = None) -> list[str]:
    if options is None:
        options = []
    options.append(option)
    return options


# Dự đoán của tôi: 
# ['Cửa sổ trời']
print("Bài 2:", add_option("Cửa sổ trời"))
# Dự đoán của tôi:
# ['Cửa sổ trời', 'Camera 360']
print("Bài 2:", add_option("Camera 360"))


# Bài 3: *args và **kwargs
def total(*prices: int) -> int:
    return sum(prices)


def build_query(**filters: str) -> str:
    return "&".join(f"{key}={value}" for key, value in filters.items())


print("Bài 3a:", total(480, 1100, 820))  # mong đợi: 2400
print("Bài 3a:", total())  # mong đợi: 0
print("Bài 3b:", build_query(brand="Toyota", model="Camry"))  # mong đợi: brand=Toyota&model=Camry
