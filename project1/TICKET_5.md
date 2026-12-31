# Ticket 5: Model SQLAlchemy (Khách hàng, Xe, Hồ sơ) + migration Alembic

## Bối cảnh
Project 1 lưu **hồ sơ gốc**: email, báo giá, hợp đồng. Sau này LLM đọc hồ sơ để trích ra tên khách, mẫu xe, giá, ngày (tuần 6–7). Ticket này dựng bảng để chứa những thứ đó, và dựng quy trình đổi schema an toàn bằng migration.

## Mục tiêu cần nắm
Làm được:
1. Chạy `alembic upgrade head`, `alembic downgrade -1`, `alembic check`. Đọc được một file migration.
2. Sửa một model, chạy `alembic revision --autogenerate -m "..."`, **đọc lại migration vừa sinh** trước khi chạy.
3. Đọc được lỗi `IntegrityError` (unique, check, khóa ngoại) qua **tên constraint** có trong thông báo lỗi.
4. Nhận ra `MissingGreenlet` và lỗi `lazy='raise'`, và biết cách sửa.

Giải thích được:
1. Engine, Session và model khác nhau thế nào. `add`, `flush` và `commit` khác nhau thế nào.
2. Vì sao trong async, truy cập một thuộc tính **không được** âm thầm chạy SQL.
3. Alembic biết DB đang ở phiên bản nào bằng cách nào, và vì sao autogenerate phải được đọc lại.
4. Vì sao test chạy trên DB thật mà các test không ảnh hưởng lẫn nhau.

## Lý thuyết

**1. Các tầng của SQLAlchemy**
```
Engine (pool kết nối, tạo 1 lần trong lifespan)
  └─ Session (1 request = 1 session): theo dõi các object, gom thay đổi
       ├─ session.add(obj)    → chỉ GHI NHẬN, chưa có SQL nào chạy
       ├─ await session.flush()  → gửi INSERT/UPDATE vào transaction; DB trả id, created_at
       └─ await session.commit() → flush + COMMIT: dữ liệu chính thức nằm trong DB
            model object (Customer, Car, Document) = một dòng trong bảng
```
- Lỗi unique hay check **không nổ ở `add`**, mà nổ ở `flush` hoặc `commit`. Đó mới là lúc SQL thật sự chạy.
- Trong một session, cùng một khóa chính luôn trả về **cùng một object Python** (identity map).

**2. Async không cho phép âm thầm chạy SQL**
- Với code đồng bộ, viết `customer.documents` thì SQLAlchemy có thể tự chạy SELECT ngay lúc đó (lazy load).
- Với async, mọi lần đi qua mạng đều phải có `await`. Nhưng `customer.documents` chỉ là đọc thuộc tính, không thể `await` được.
- Nếu SQLAlchemy cần chạy SQL ở đây, nó báo `MissingGreenlet: ... Was IO attempted in an unexpected place?`

Hai chỗ hay dính lỗi này, và cách project xử lý:
- **Quan hệ chưa được nạp.** Project đặt `lazy="raise"` để lỗi báo ngay và rõ ràng. Cách sửa là nạp trước bằng `select(...).options(selectinload(Customer.documents))`.
- **Đọc thuộc tính sau `commit`.** Mặc định, commit đánh dấu mọi thuộc tính là "cũ", lần đọc sau phải SELECT lại. Project đặt `expire_on_commit=False` để tránh việc này.

**3. `Mapped[...]` mô tả cả kiểu Python lẫn schema**
- Giống FastAPI, SQLAlchemy đọc type hints lúc chạy.
- `Mapped[str]` cho ra cột `NOT NULL`. `Mapped[str | None]` cho phép `NULL`.
- Chi tiết thêm ghi trong `mapped_column(...)`: độ dài, `unique`, khóa ngoại, default.

**4. Alembic: chuỗi phiên bản của schema**
```
(trống) ──0001 customers cars documents──▶ ──0002 ...──▶ head
bảng alembic_version trong DB ghi: "đang ở 0001"
upgrade head: chạy upgrade() của các bản còn thiếu, theo thứ tự
downgrade -1: chạy downgrade() của bản hiện tại
```
- **Autogenerate** so sánh `Base.metadata` (các model) với DB thật rồi viết ra một bản nháp. Bản nháp này **phải đọc lại**, vì có những thứ nó không làm. Ví dụ ở ticket này: nó không xóa kiểu ENUM khi downgrade (đã sửa tay trong `0001`).
- `alembic check` báo lỗi nếu model và migration lệch nhau. Có test chạy lệnh này.
- Quy tắc đặt tên constraint (`NAMING_CONVENTION`) giúp mọi constraint có tên cố định, như `uq_customers_phone`. Nhờ vậy migration sau sửa hoặc xóa được constraint, và thông báo lỗi chỉ thẳng vào constraint bị vi phạm.

**5. Mỗi test chạy trong một transaction rồi rollback**
- Fixture `migrated_db` chạy một lần cho cả phiên test: xóa sạch DB test rồi dựng lại bằng **chính các migration**.
- Fixture `session` mở một transaction cho mỗi test. Hết test thì rollback, nên test sau luôn thấy DB trống.
- `join_transaction_mode="create_savepoint"`: khi test gọi `commit()`, chỉ một SAVEPOINT được chốt. Transaction bên ngoài vẫn rollback được.

## Bảng
- **customers**: `full_name`, `phone` và `email` (mỗi trường unique, được phép NULL), `created_at`.
- **cars**:
  - `vin` (số khung, unique), `brand`, `model`.
  - `year`, có CHECK trong khoảng 1990–2100.
  - `price_vnd` kiểu BIGINT, có CHECK lớn hơn 0. Tiền là số nguyên, không dùng float.
- **documents**:
  - `kind` là ENUM, gồm email, quote, contract.
  - `status` là ENUM, gồm pending, extracted, failed.
  - `raw_text`, `error`.
  - `extracted` kiểu JSONB, chứa kết quả LLM trích xuất.
  - `customer_id` và `car_id` có thể NULL, khóa ngoại dùng `RESTRICT`.

## Cách chạy (trong `project1/`)
```
uv run alembic upgrade head                      # dựng bảng ở DB dev
uv run alembic current                           # đang ở phiên bản nào
uv run alembic revision --autogenerate -m "..."  # sau khi sửa model
uv run alembic check                             # model và migration có khớp không
uv run pytest                                    # tự dựng schema ở dealer_test
```

## Bắt bug (chưa trả lời)

Một đồng nghiệp thấy `create_session_factory` dài dòng nên rút gọn thành:

```python
def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine)
```

Test model vẫn xanh. Đến Ticket 6, endpoint tạo khách hàng trả về 500, terminal uvicorn in ra:

```
  File ".../api/customers.py", line 31, in create_customer
    return CustomerOut(id=customer.id, full_name=customer.full_name)
sqlalchemy.exc.MissingGreenlet: greenlet_spawn has not been called; can't call await_() here.
Was IO attempted in an unexpected place?
```

Dòng ngay trước đó là `await session.commit()`, và insert đã thành công (khách hàng có trong DB).

Câu hỏi: vì sao chỉ đọc `customer.id` mà lại có I/O? Sửa ở file nào?
