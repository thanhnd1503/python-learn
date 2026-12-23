def parse_stock(text: str) -> int:
    try:
        stock = int(text)
    except ValueError:
        print(f"Tồn kho không hợp lệ: {text}")
        return 0
    else:
        print(f"Đọc được: {stock}")
        return stock
    finally:
        print(f"Xong: {text}")


print(parse_stock("5"))
print("---")
print(parse_stock("năm"))
