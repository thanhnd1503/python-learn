# LeetCode 49 · Group Anagrams
# Cho list các chuỗi, gom các chuỗi là anagram của nhau vào cùng một nhóm.
# Thứ tự các nhóm và thứ tự trong nhóm không quan trọng.


def group_anagrams(words: list[str]) -> list[list[str]]:
    groups: dict[str, list[str]] = {}

    for word in words:
        # Bước 1: tạo "chữ ký" của word: sắp xếp các ký tự rồi ghép lại thành chuỗi
        key =  "".join(sorted(word))

        # Bước 2: nếu key chưa có trong groups thì tạo list rỗng, rồi thêm word vào
        if key not in groups:
            groups[key] = []
        groups[key].append(word)

    # Bước 3: trả về các nhóm (chỉ lấy phần value của dict, dạng list)
    return list(groups.values())


if __name__ == "__main__":
    print(group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]))
    # [['eat', 'tea', 'ate'], ['tan', 'nat'], ['bat']]
    print(group_anagrams([""]))  # [['']]
    print(group_anagrams(["a"]))  # [['a']]
