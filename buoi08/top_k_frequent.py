# LeetCode 347 · Top K Frequent Elements
# Cho list số nguyên nums và số k. Trả về k phần tử xuất hiện nhiều nhất.
# Thứ tự trong kết quả không quan trọng.


def top_k_frequent(nums: list[int], k: int) -> list[int]:
    # Bước 1: đếm số lần xuất hiện của từng số (giống Buổi 1, Buổi 5)
    counts: dict[int, int] = {}
    for num in nums:
        if num not in counts:
            counts[num] = 0
        counts[num] += 1

    # Bước 2: sắp xếp các số (key của counts) theo số lần xuất hiện, nhiều nhất đứng đầu
    sorted_nums = sorted(counts.keys(), key=lambda x: counts[x], reverse=True)

    # Bước 3: lấy k phần tử đầu tiên
    return sorted_nums[:k]


if __name__ == "__main__":
    print(top_k_frequent([1, 1, 1, 2, 2, 3], 2))  # [1, 2]
    print(top_k_frequent([1], 1))  # [1]
    print(top_k_frequent([4, 4, 5, 5, 5, 6], 1))  # [5]
