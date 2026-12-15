# Buổi 4 · Phần 1: Module & import (so với TypeScript)

## So sánh nhanh

```typescript
// inventory.ts
export const STOCK: Record<string, number> = { VF8: 5, VF9: 2 };
export function hasStock(model: string): boolean { ... }

// main.ts
import { hasStock } from "./inventory";
import * as inventory from "./inventory";
```

```python
# inventory.py
STOCK: dict[str, int] = {"VF8": 5, "VF9": 2}

def has_stock(model: str) -> bool: ...

# main.py
from inventory import has_stock
import inventory
```

| TypeScript | Python | Ghi chú |
|---|---|---|
| Mỗi file `.ts` là một module | Mỗi file `.py` là một module | Tên module = tên file, bỏ `.py` |
| `export` | (không có) | Mọi thứ ở cấp ngoài cùng của file đều import được |
| Không `export` = private | Đặt tên `_ten` | Chỉ là quy ước, giống `self._price` |
| `import { a } from "./x"` | `from x import a` | |
| `import * as x from "./x"` | `import x` rồi dùng `x.a` | Cách này hay dùng trong Python |
| `import { a as b } from "./x"` | `from x import a as b` | |
| `index.ts` (barrel) | `__init__.py` trong thư mục | Biến thư mục thành package (học ở phần 2) |
| `require.main === module` | `if __name__ == "__main__":` | Code chỉ chạy khi file được chạy trực tiếp |

Điểm mới quan trọng: **mỗi module có biến `__name__`**.
- File được chạy trực tiếp (`python main.py`): `__name__ == "__main__"`
- File bị import: `__name__` là tên module, ví dụ `"inventory"`

## Bài 1: ĐOÁN trước khi chạy

2 file sau đã được tạo sẵn trong `buoi04/`:

```python
# buoi04/inventory.py
print(f"[inventory] đang nạp, __name__ = {__name__}")

STOCK: dict[str, int] = {"VF8": 5, "VF9": 2}


def has_stock(model: str) -> bool:
    return STOCK.get(model, 0) > 0


if __name__ == "__main__":
    print("[inventory] chạy trực tiếp")
```

```python
# buoi04/main.py
import inventory
from inventory import has_stock, STOCK

print(f"[main] __name__ = {__name__}")
print(has_stock("VF9"))

inventory.STOCK["VF9"] = 0
print(has_stock("VF9"))
print(STOCK["VF9"])
```

**Chưa chạy vội.** Ghi dự đoán + một câu lý do cho từng câu:

- **(A)** Chạy `uv run python buoi04/main.py`: in ra những dòng nào, theo thứ tự nào?
  Dòng `[inventory] đang nạp...` xuất hiện **mấy lần**, khi `main.py` có tới 2 câu import?
- **(B)** Chạy `uv run python buoi04/inventory.py`: in ra những dòng nào?
- **(C)** Ở cuối `main.py`, `print(STOCK["VF9"])` in ra `2` hay `0`?
  Gợi ý: nhớ lại `b = a` ở Buổi 3.

Sau khi ghi xong dự đoán thì chạy thử, rồi gửi mình cả dự đoán lẫn kết quả thực tế.

## Tiếp theo
Bài 2: tổ chức thành package (`__init__.py`), chuẩn bị cho CLI đọc CSV.

---

# Buổi 4 · Phần 2: Package & `__init__.py`

## Lý thuyết

**Package = thư mục chứa nhiều module**, có file `__init__.py`.

```
buoi04/
├── app.py                  ← file chạy (điểm khởi động, như main.ts)
└── dealership/             ← package
    ├── __init__.py         ← "cửa chính" của package, như index.ts
    ├── models.py           ← module: dealership.models
    └── stock.py            ← module: dealership.stock
```

| TypeScript | Python |
|---|---|
| Thư mục `dealership/` + `index.ts` | Thư mục `dealership/` + `__init__.py` |
| `import { Car } from "./dealership/models"` | `from dealership.models import Car` (dấu `.` thay cho `/`) |
| Trong cùng thư mục: `import { Car } from "./models"` | Trong cùng package: `from .models import Car` (dấu `.` đầu = "thư mục hiện tại") |
| `index.ts`: `export { Car } from "./models"` | `__init__.py`: `from .models import Car` |
| `import { Car } from "./dealership"` | `from dealership import Car` |

3 ý cần nhớ:
1. **`import dealership`** = chạy file `dealership/__init__.py`. Tên nào có trong `__init__.py` thì import thẳng từ `dealership` được.
2. **Import tuyệt đối** (`from dealership.models import ...`) đi từ thư mục của file bạn chạy. Chạy `uv run python buoi04/app.py` thì Python tìm module bắt đầu từ `buoi04/`.
3. **Import tương đối** (`from .models import ...`) chỉ dùng **bên trong package**, để các module trong cùng package gọi nhau.

## Bài 2: điền `???`

File khung đã được tạo sẵn. Làm lần lượt từng bước:

- **Bước 1:** `dealership/stock.py` cần class `Car` từ `models.py` cùng package. Điền dòng import.
- **Bước 2:** `dealership/__init__.py` đưa `Car`, `total_stock`, `find_by_brand` ra "cửa chính".
- **Bước 3:** `app.py` import 3 tên trên **từ package `dealership`** (không đi vào `.models` / `.stock`), rồi chạy:
  `uv run python buoi04/app.py`

Kết quả mong đợi:
```
Tổng tồn kho: 12
[Car(model='VF8', brand='VinFast', price=1000, stock=5), Car(model='VF9', brand='VinFast', price=1500, stock=2)]
```
