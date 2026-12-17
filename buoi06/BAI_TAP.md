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

---

# Buổi 6 · Phần 3: `argparse`, nhận tham số từ dòng lệnh

## Lý thuyết

```typescript
// Node: commander
program
  .option("--brand <brand>", "Lọc theo hãng xe")
  .option("--min-stock <n>", "Tồn kho tối thiểu", parseInt, 0);
program.parse();
const opts = program.opts();     // opts.brand, opts.minStock
```

```python
# Python: argparse (có sẵn, không cần cài)
import argparse

parser = argparse.ArgumentParser(description="Tra cứu tồn kho xe")
parser.add_argument("--brand", help="Lọc theo hãng xe")
parser.add_argument("--min-stock", type=int, default=0, help="Tồn kho tối thiểu")
args = parser.parse_args()       # args.brand, args.min_stock
```

| Node | Python | Ghi chú |
|---|---|---|
| `process.argv` | `sys.argv` | List chuỗi thô, ít khi dùng trực tiếp |
| `commander` / `yargs` | `argparse` | Có sẵn trong thư viện chuẩn |
| `.option("--brand <x>")` | `add_argument("--brand")` | Bắt đầu bằng `--` là tham số tùy chọn |
| `parseInt` | `type=int` | argparse tự đổi kiểu và báo lỗi nếu sai |
| Giá trị mặc định | `default=...` | Không ghi `default` thì mặc định là `None` |
| `program.opts()` | `parser.parse_args()` | Trả về object `Namespace`, đọc bằng dấu chấm |
| `--help` tự sinh | `--help` / `-h` tự sinh | Lấy chữ từ `description` và `help` |

## Bài 1: ĐOÁN trước khi chạy

File `buoi06/doan_argparse.py` đã được tạo sẵn. Ghi dự đoán + lý do cho từng lệnh (chạy từ `~/hoc-python`):

- **(A)** `uv run python buoi06/doan_argparse.py`
  In ra 2 dòng gì? `args.brand` là gì khi không truyền `--brand`?
- **(B)** `uv run python buoi06/doan_argparse.py --brand VinFast --min-stock 3`
  Thuộc tính tương ứng với `--min-stock` có tên là gì (trong Python, tên biến có được chứa dấu `-` không)? Kiểu của nó là `str` hay `int`? So với `DictReader` hôm qua thì sao?
- **(C)** `uv run python buoi06/doan_argparse.py --min-stock nhieu`
  Chuyện gì xảy ra?

Sau đó chạy thêm `uv run python buoi06/doan_argparse.py --help` để xem argparse tự sinh hướng dẫn.

## Bài 2: CLI tồn kho xe (`buoi06/cli.py`)

Chia làm 3 hàm, giống tách controller / service bên NestJS:

```
main()          ← "controller": nhận lệnh, gọi các hàm khác, in kết quả
 ├─ parse_args()     ← đọc tham số dòng lệnh
 ├─ load_cars()      ← đọc CSV (đã có từ Phần 2)
 └─ filter_cars()    ← "service": logic lọc, không biết gì về argparse
```

`filter_cars` nhận giá trị bình thường (`brand`, `min_stock`) chứ không nhận `args`, nên sau này test dễ, không cần giả lập dòng lệnh.

Cú pháp mới: `brand: str | None` nghĩa là "chuỗi hoặc None", giống `brand: string | null` bên TS.

- **Bước 1:** `parse_args`: khai báo `--brand` và `--min-stock`.
- **Bước 2:** `filter_cars`: (a) lọc theo hãng nếu có, (b) lọc theo tồn kho tối thiểu.
- **Bước 3:** `main`: gọi `filter_cars` với giá trị lấy từ `args`.

Kết quả mong đợi:
```
$ uv run python buoi06/cli.py --min-stock 1
VinFast VF8 - giá 1000 - tồn 5
VinFast VF9 - giá 1500 - tồn 2
Toyota Camry - giá 1200 - tồn 5
Tìm thấy 3 mẫu xe

$ uv run python buoi06/cli.py --brand VinFast --min-stock 3
VinFast VF8 - giá 1000 - tồn 5
Tìm thấy 1 mẫu xe
```
