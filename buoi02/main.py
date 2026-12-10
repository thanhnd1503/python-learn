"""Buổi 2 · Phần 1: tuple và set. Chạy: uv run buoi02/main.py"""


# Bài 1: tuple — trả về nhiều giá trị cùng lúc
def min_max(prices: list[int]) -> tuple[int, int]:
    if not prices:
        raise ValueError("Danh sách giá rỗng")
    lo = hi = prices[0]
    for price in prices:
        if price < lo:
            lo = price
        if price > hi:
            hi = price
    return (lo, hi)


lo, hi = min_max([480, 1100, 820, 650])
print("Bài 1:", lo, hi)  # mong đợi: 480 1100


# Bài 2: set — khách hàng của 2 showroom (mã khách)
showroom_a = ["KH01", "KH02", "KH03", "KH02", "KH05"]
showroom_b = ["KH03", "KH04", "KH05", "KH05"]
seta = set(showroom_a)
setb = set(showroom_b)

both = seta & setb
only_a = seta - setb
all_customers = seta | setb
print("Bài 2 cả hai:", both)  # mong đợi: {'KH03', 'KH05'}
print("Bài 2 chỉ A:", only_a)  # mong đợi: {'KH01', 'KH02'}
print("Bài 2 tất cả:", all_customers)  # mong đợi: 5 mã KH01..KH05


# Bài 3: LeetCode 217 · Contains Duplicate
def contains_duplicate(nums: list[int]) -> bool:
    seen = set(nums)
    return len(seen) < len(nums)


print("Bài 3:", contains_duplicate([1, 2, 3, 1]))  # mong đợi: True
print("Bài 3:", contains_duplicate([1, 2, 3, 4]))  # mong đợi: False
