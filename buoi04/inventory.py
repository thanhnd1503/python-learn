print(f"[inventory] đang nạp, __name__ = {__name__}")

STOCK: dict[str, int] = {"VF8": 5, "VF9": 2}


def has_stock(model: str) -> bool:
    return STOCK.get(model, 0) > 0


if __name__ == "__main__":
    print("[inventory] chạy trực tiếp")
