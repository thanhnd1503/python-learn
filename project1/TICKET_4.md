# Ticket 4: Khung Project 1 (FastAPI + PostgreSQL + cấu hình + /health)

## Bối cảnh
Project 1 là API lưu và tra cứu hồ sơ khách hàng (email, báo giá, hợp đồng xe) mà LLM đã trích xuất. Trước khi có bảng và CRUD, cần một bộ khung:
- Có DB để chạy.
- Đọc cấu hình an toàn.
- Có endpoint `/health` để docker và load balancer biết app còn dùng được không.

## Mục tiêu cần nắm
Làm được:
1. Chạy project từ đầu: `docker compose up -d`, sau đó `uvicorn ... --factory --reload`, mở `/docs` và gọi `/health`.
2. Kiểm tra một endpoint bằng `/docs`, `curl` và `pytest`.
3. Đọc lỗi theo status code:
   - 422 là input sai: đọc `loc` và `msg`.
   - 500 là code lỗi: đọc traceback trong terminal uvicorn, từ dưới lên, tìm file của mình.
   - 503 là thứ app phụ thuộc vào đang hỏng: đọc dòng `WARNING` trong log.
   - App không khởi động được là do cấu hình.
4. Thêm một endpoint GET: biết tham số nào lấy từ path, tham số nào lấy từ query.

Giải thích được:
1. uvicorn là server lo phần mạng, FastAPI là app lo route và kiểm tra input. Hai bên nói chuyện qua ASGI.
2. Mỗi request là một coroutine trên một event loop, nên endpoint `async def` không được gọi code chặn. Đó là lý do dùng `asyncpg`.
3. Dữ liệu từ ngoài vào phải qua Pydantic: cấu hình sai thì app dừng ngay lúc khởi động. Nhưng DB chết thì app vẫn khởi động được.
4. Engine được tạo trong `lifespan`, không tạo ở cấp module, vì module chạy ngay khi được import.

## Lý thuyết

**1. Một request đi qua những đâu**
```
curl ──HTTP──▶ uvicorn (server, chạy MỘT event loop)
                 │ ASGI: await app(scope, receive, send)
                 ▼
              FastAPI: tìm route → chạy các Depends → gọi health()
                 ▼
              health() là một coroutine; await ping() thì nhường loop trong lúc chờ DB
```
- Mỗi request là một coroutine. Code chặn (`time.sleep`, `requests`, `psycopg2`) trong `async def` làm mọi request khác đứng chờ.
- Endpoint viết bằng `def` thường thì FastAPI đưa vào threadpool, nên không chặn loop.
- Production chạy `--workers N` (N process), vì mỗi loop chỉ dùng được 1 nhân CPU do GIL.

**2. Vòng đời app (`lifespan`)**
- Phần trước `yield` chạy lúc khởi động: tạo tài nguyên dùng chung một lần và lưu vào `app.state`.
- Phần sau `yield` chạy lúc tắt: đóng tài nguyên.
- Không tạo những thứ này ở cấp module, vì module chạy ngay khi được import. Vì vậy dùng `--factory`.

**3. Type hints có tác dụng lúc chạy trong FastAPI**
- FastAPI đọc chữ ký hàm để biết mỗi tham số lấy từ đâu: path, query, body (model Pydantic), hay `Depends`.
- `Depends` chạy mỗi request. Trong cùng một request, một dependency chỉ chạy một lần.

**4. Pydantic kiểm tra ở biên**
- Mọi dữ liệu từ ngoài vào (env, JSON, output LLM) phải qua model: ép kiểu và kiểm tra. Qua được bước này thì code bên trong tin được kiểu.
- Fail fast: cấu hình sai thì app chết ngay lúc khởi động.
- `SecretStr` không bao giờ tự in giá trị thật ra.

**5. `lru_cache`**
- Nhớ kết quả theo tham số. `get_settings()` chỉ chạy một lần trong cả process.
- Đổi env sau đó thì không có tác dụng. Vì vậy test truyền `Settings` thẳng vào `create_app`.

## Yêu cầu và tiêu chí hoàn thành
- `docker compose up -d` chạy PostgreSQL 16 ở cổng **5433**, vì cổng 5432 trên máy đã có project khác dùng. Có 2 DB: `dealer` để dev, `dealer_test` để pytest.
- Cấu hình đọc từ biến môi trường hoặc `.env`:
  - Thiếu `DATABASE_URL`, hoặc URL không dùng driver `postgresql+asyncpg`, thì app **dừng ngay lúc khởi động** và báo rõ lỗi.
  - Mật khẩu không bao giờ hiện ra trong log hay `repr`.
- `GET /health`:
  - DB ổn thì trả `200 {"status": "ok", "database": "ok"}`.
  - DB chết hoặc chậm quá 2 giây thì trả `503 {"status": "degraded", "database": "unavailable"}`.
  - Chi tiết lỗi chỉ ghi vào log, không trả ra ngoài.
- DB chết thì app **vẫn khởi động được**. DB sống lại thì `/health` trở về 200 mà không cần khởi động lại app.
- Test chỉ dùng `dealer_test`, không bao giờ chạm vào DB dev.
- `pytest`, `mypy --strict` và `ruff` đều sạch.

## Kế hoạch: các phần gọi nhau thế nào

```
uvicorn --factory ──▶ create_app(settings)          main.py
                        ├─ lifespan: lúc khởi động create_engine(settings)   db.py
                        │            lúc tắt engine.dispose()
                        └─ router /health                                     api/health.py
                              ├─ Depends(get_engine)    ← lấy app.state.engine
                              ├─ Depends(get_settings)  ← Settings (lru_cache)  config.py
                              └─ ping(engine, timeout)  → SELECT 1              db.py
```

## Cheat sheet

**pydantic-settings**
- `class Settings(BaseSettings)`: mỗi trường là một biến môi trường, không phân biệt hoa thường. Giá trị được ép kiểu và kiểm tra lúc tạo object.
- Thứ tự ưu tiên: tham số truyền vào, rồi biến môi trường, rồi `.env`, cuối cùng là giá trị mặc định.
- `SecretStr`: `repr` và `str` chỉ hiện `**********`. Lấy giá trị thật bằng `.get_secret_value()`.
- `@field_validator("ten")` + `@classmethod` dùng để tự viết quy tắc kiểm tra. Validator ném `ValueError` thì Pydantic biến nó thành `ValidationError`.

**FastAPI**
- `Depends(f)`: FastAPI tự gọi `f` mỗi request rồi truyền kết quả vào. Viết dạng `x: Annotated[Kiểu, Depends(f)]`.
- `app.dependency_overrides[f] = g`: thay `f` bằng `g` trong toàn bộ app. Thường dùng cho test hoặc khi lắp app.
- `lifespan`: một async context manager. Phần trước `yield` chạy lúc khởi động, phần sau `yield` chạy lúc tắt. Đây là nơi tạo và đóng tài nguyên dùng chung như engine DB.
- `response_model=HealthOut` kiểm tra và lọc dữ liệu trả về theo schema. Tham số `response: Response` cho phép đổi status code.

**SQLAlchemy async**
- `create_async_engine(url)` tạo engine kèm connection pool. Lúc tạo **chưa kết nối gì**, kết nối chỉ mở khi dùng lần đầu.
- `async with engine.connect() as conn: await conn.execute(text("SELECT 1"))`.
- `pool_pre_ping=True`: trước khi lấy một kết nối ra khỏi pool, engine kiểm tra kết nối đó còn sống không. Kết nối chết thì bỏ và mở kết nối mới.

## Cách chạy (trong thư mục `project1/`)
```
docker compose up -d --wait          # chạy PostgreSQL
cp .env.example .env                 # lần đầu
uv run uvicorn dealer.main:create_app --factory --reload
curl localhost:8000/health
uv run pytest && uv run mypy src tests && uv run ruff check
```
