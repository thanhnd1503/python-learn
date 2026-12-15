# LeetCode 242 · Valid Anagram
# Cho 2 chuỗi s và t. Trả về True nếu t là anagram của s
# (cùng các ký tự, cùng số lần xuất hiện, chỉ khác thứ tự).


def is_anagram(s: str, t: str) -> bool:
    # Bước 1: guard clause: độ dài khác nhau thì chắc chắn không phải anagram
    if len(s) != len(t):
        return False

    # Bước 2: đếm số lần xuất hiện của từng ký tự trong s
    counts: dict[str, int] = {}
    for char in s:
        counts[char] = counts.get(char, 0) + 1

    # Bước 3: duyệt t, trừ dần trong counts.
    # Ký tự không có hoặc đã hết (về 0) thì return False ngay.
    for char in t:
        if char not in counts or counts[char] == 0:
            return False
        counts[char] -= 1

    return True


if __name__ == "__main__":
    print(is_anagram("anagram", "nagaram"))  # True
    print(is_anagram("rat", "car"))  # False
    print(is_anagram("aab", "abb"))  # False
    print(is_anagram("", ""))  # ĐOÁN trước khi chạy: ?
