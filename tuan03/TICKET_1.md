# Tuần 3 · Setup + Ticket 1: Báo cáo feed tồn kho từ nhà cung cấp

## Phần 0: Setup tooling (khoảng 10')

Như setup ESLint + Prettier + Jest cho một repo TS mới:

- Thêm dev deps: `ruff`, `pytest` (`uv add --dev ...`).
- Trong `pyproject.toml`:
  - `[tool.mypy]`: `strict = true`
  - `[tool.ruff]`: `line-length` tùy bạn (gợi ý 100); `[tool.ruff.lint]` `select` ít nhất `E, F, I, UP, B, SIM`
  - Code cũ `buoi*/` không cần đạt chuẩn mới: loại khỏi ruff/mypy (tra `extend-exclude` của ruff, `exclude` của mypy).
- Tiêu chí: `uv run ruff check`, `uv run ruff format --check`, `uv run mypy .` đều sạch (khi chưa có code tuần 3).

Tài liệu: https://docs.astral.sh/ruff/configuration/ · https://mypy.readthedocs.io/en/stable/config_file.html

---

## Cheat sheet TS → Python cho ticket này

| Nhu cầu | TS / Node | Python |
|---|---|---|
| Sinh giá trị lười (lazy) | `function* gen() { yield x }` | `def gen(): yield x` (hàm có `yield` tự thành generator) |
| Kiểu của generator | `Generator<T>` / `Iterable<T>` | `Iterator[T]` hoặc `Iterable[T]` từ `collections.abc` |
| Biểu thức lười | (không có sẵn) | `(f(x) for x in xs)`: ngoặc tròn, không tạo list |
| Đọc file từng dòng | `readline.createInterface(stream)` | `for line in file:` / `csv.reader(file)` đã lười sẵn |
| Dọn tài nguyên | `try/finally`, TS 5.2 `using` | `with ...:` (context manager) |
| Tự viết context manager | `[Symbol.dispose]()` | `@contextlib.contextmanager` + `yield`, hoặc class có `__enter__`/`__exit__` |
| Đo thời gian | `performance.now()` | `time.perf_counter()` |
| Lỗi có nguyên nhân | `new Error(msg, { cause: e })` | `raise MyError(msg) from e` |
| Lỗi mang dữ liệu | `class E extends Error { constructor(public line: number) }` | `class E(Exception)` + `__init__` gọi `super().__init__(msg)` |
| Object bất biến | `readonly` / `Object.freeze` | `@dataclass(frozen=True, slots=True)` |
| Đếm / cộng dồn theo key | `Map` + `?? 0` | `collections.Counter`, `defaultdict(int)` |
| Parse ngày ISO | `new Date("2026-12-01")` | `date.fromisoformat("2026-12-01")` (ném `ValueError` nếu sai) |
| Bộ nhớ tối đa của tiến trình | `process.memoryUsage()` | `resource.getrusage(resource.RUSAGE_SELF).ru_maxrss` (KB trên Linux) |

Điểm khác Node cần nhớ: generator Python **chỉ duyệt được một lần**. Duyệt lần hai sẽ ra rỗng, không báo lỗi.

---

## Ticket 1

### Bối cảnh
Mỗi ngày nhà cung cấp gửi file CSV tồn kho rất lớn (có thể hàng chục triệu dòng). Đại lý cần một báo cáo nhanh: tồn kho theo hãng, và danh sách dòng lỗi để gửi lại cho nhà cung cấp. File **không được nạp hết vào RAM**.

Dữ liệu mẫu: `uv run python tuan03/scripts/gen_feed.py` → `tuan03/data/supplier_feed.csv` (1 triệu dòng, khoảng 0,3% lỗi, không commit).

Cột: `sku, model, brand, price, stock, updated_at`

### Yêu cầu
1. **Model:** `FeedRow`: dataclass bất biến, đúng kiểu (`price: int`, `stock: int`, `updated_at: date`).
2. **Exception:** một lỗi gốc `FeedError(Exception)`, và `InvalidRowError(FeedError)` mang **số dòng** và **lý do**. Lý do phải đọc được, ví dụ `"stock không phải số nguyên: 'năm'"`. Lỗi parse gốc (`ValueError`) được nối bằng `from`.
3. **Quy tắc hợp lệ:** đủ 6 cột; `sku`, `model`, `brand` không rỗng; `price` là số nguyên > 0; `stock` là số nguyên ≥ 0; `updated_at` là ngày ISO hợp lệ.
4. **Đọc lười:** đọc file bằng **generator**, mỗi lần một dòng. Dòng lỗi **không làm dừng** việc xử lý. Cách báo dòng lỗi ra ngoài là **quyết định thiết kế của bạn** (gợi ý vài hướng: yield kiểu union, callback `on_error`, hay generator trả về 2 luồng...). Ghi 2–3 câu lý do chọn cách đó vào đầu file.
5. **Tổng hợp:** tồn kho theo hãng, sắp giảm dần. Không tạo list chứa toàn bộ dòng.
6. **Đo thời gian:** tự viết context manager `timer(label)`, in `"<label>: 1.23s"` khi ra khỏi khối `with`. Viết bằng `@contextmanager`. Phần thưởng thêm: viết bản class `__enter__`/`__exit__` và giải thích khi nào chọn cách nào.
7. **CLI:** `uv run python tuan03/feed_report.py tuan03/data/supplier_feed.csv` in ra:
   - số dòng hợp lệ / lỗi
   - tồn kho theo hãng
   - 10 lỗi đầu tiên (số dòng + lý do)
   - thời gian chạy và bộ nhớ tối đa (MB)

   File không tồn tại thì in thông báo dễ hiểu và thoát với mã 1, không in traceback.

### Tiêu chí hoàn thành
- [ ] Chạy đúng trên file 1 triệu dòng; **bộ nhớ tối đa < 50MB**. Thử với 5 triệu dòng thì bộ nhớ gần như không tăng.
- [ ] Mỗi loại lỗi trong 6 loại của `gen_feed.py` đều được bắt với lý do rõ ràng.
- [ ] `mypy --strict`, `ruff check`, `ruff format --check` sạch.
- [ ] Tổ chức file tùy bạn (một file hay một package nhỏ), nhưng tách **logic đọc/validate** khỏi **CLI** để ticket 3 viết test được.

### Ngoài phạm vi
Test (để ticket 3), async (ticket 2), lưu DB.

### Cách nộp
Làm xong phần nào gửi phần đó để review, hoặc gửi một lần. Mình review như một PR.
