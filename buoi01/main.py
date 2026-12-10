"""Buổi 1 · Kiểu dữ liệu và collections. Chạy: uv run buoi01/main.py"""

from collections import Counter

# Bài 1: lấy tên các xe có giá trên 500 (triệu) bằng list comprehension
cars = [
    {"model": "Vios", "price": 480},
    {"model": "Camry", "price": 1100},
    {"model": "Corolla Cross", "price": 820},
]
expensive = [car["model"] for car in cars if car["price"] > 500] 
print("Bài 1:", expensive)  # mong đợi: ['Camry', 'Corolla Cross']


# Bài 2: đếm số lần xuất hiện của từng chữ cái
text = "dealership"
counts = {}
for char in text:
    if char in counts:
        counts[char] += 1
    else:
        counts[char] = 1
print("Bài 2 (tự đếm):", counts)
print("Bài 2 (Counter):", Counter(text))


# Bài 3: Two Sum, dùng dict thay cho Map
def two_sum(nums: list[int], target: int) -> list[int]:
    seen = {}
    for i, num in enumerate(nums):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []


print("Bài 3:", two_sum([2, 7, 11, 15], 9))  # mong đợi: [0, 1]
