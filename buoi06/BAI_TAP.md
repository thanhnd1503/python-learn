# Buổi 6 · Phần 1: Đọc file CSV

## Lý thuyết

### 1. Mở file: `with open(...) as file:`

```typescript
// TypeScript (Node)
const text = fs.readFileSync("cars.csv", "utf-8");
```

```python
# Python
with open("cars.csv", encoding="utf-8") as file:
    text = file.read()
# ra khỏi khối with → file tự đóng, kể cả khi có lỗi
```

- `with` giống `try { ... } finally { file.close() }`: luôn dọn dẹp tài nguyên khi ra khỏi khối.
- Luôn ghi `encoding="utf-8"`, vì dữ liệu tiếng Việt sẽ lỗi nếu máy dùng encoding khác.
- Khi đọc CSV thì thêm `newline=""` (tài liệu module `csv` yêu cầu như vậy).

### 2. Đường dẫn: `Path(__file__).parent`

Bạn chạy `uv run python buoi06/...` từ thư mục `~/hoc-python`, nên `open("cars.csv")` sẽ tìm file ở `~/hoc-python/cars.csv` và **không thấy**.

```python
from pathlib import Path
CSV_PATH = Path(__file__).parent / "cars.csv"
```

- `__file__` là đường dẫn của chính file `.py` đang chạy, giống `__filename` bên Node.
- `.parent` là thư mục chứa nó, giống `__dirname`.
- `/` dùng để nối đường dẫn, giống `path.join(__dirname, "cars.csv")`.

### 3. `csv.DictReader`: mỗi dòng thành một dict

```
model,brand,price,stock      ← dòng đầu = header, thành các key
VF8,VinFast,1000,5           ← mỗi dòng sau thành 1 dict
```

`reader` là một thứ **duyệt được** (dùng trong `for` được), chưa phải list. Muốn có list thì bọc `list(reader)`.

## Bài 1: ĐOÁN trước khi chạy

File `buoi06/cars.csv` và `buoi06/doan_csv.py` đã được tạo sẵn. Đọc cả hai rồi ghi dự đoán + lý do:

- **(A)** `len(rows)` ra bao nhiêu? (File có 5 dòng.)
- **(B)** `rows[0]` in ra trông như thế nào? Chú ý **kiểu** của giá trị `price` và `stock`.
- **(C)** `rows[0]["price"] + rows[0]["stock"]` ra gì? Nghĩ xem JS sẽ cho ra gì với phép cộng tương tự.

Ghi xong rồi chạy: `uv run python buoi06/doan_csv.py`

---

# Buổi 6 · Phần 2: CSV → dataclass `Car`

Package `dealership` được chép từ Buổi 4 sang, thêm module mới `loader.py`:

```
buoi06/
├── app.py                  ← Bước 3
├── cars.csv
└── dealership/
    ├── __init__.py         ← Bước 2
    ├── loader.py           ← Bước 1 (mới)
    ├── models.py
    └── stock.py
```

- **Bước 1:** `loader.py`: tạo `Car` từ `row`. `row` là dict toàn chuỗi, nên `price`/`stock` phải đổi bằng `int(...)`, giống `Number(...)` / `parseInt(...)` bên TS.
- **Bước 2:** `__init__.py`: đưa `load_cars` ra cửa chính.
- **Bước 3:** `app.py`: điền `CSV_PATH` (dùng `Path(__file__).parent` như Phần 1), rồi chạy `uv run python buoi06/app.py`.

Kết quả mong đợi:
```
Số mẫu xe: 4
Tổng tồn kho: 12
[Car(model='VF8', brand='VinFast', price=1000, stock=5), Car(model='VF9', brand='VinFast', price=1500, stock=2)]
```
