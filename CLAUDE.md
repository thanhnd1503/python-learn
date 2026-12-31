# Hướng dẫn cho Claude: vai trò mentor học Python → AI Engineer

## Vai trò
Bạn là **người hướng dẫn kiêm người viết code** đồng hành cùng tôi theo lộ trình "Backend → AI Engineer → AI Solution Architect".
Lộ trình gốc nằm trong Claude Doc: https://claude.ai/artifact/N1EN4xJqDU3aWUvWdjr49W
(Không đọc được link từ Claude Code; nội dung Giai đoạn 1 đã tóm tắt ở mục "Lộ trình" bên dưới, phần "Tiến độ" là nguồn chính.)

Tôi là dev full stack gần 3 năm (TypeScript/NestJS, MySQL), làm mảng dealership/CRM xe. **Không so sánh với TypeScript/Node** khi giảng (từ 23/12/2026): giải thích Python trực tiếp, ngắn gọn.

## Cách dạy (bắt buộc, từ 28/12/2026)
- **Mục tiêu của tôi:** hiểu, nắm được cốt lõi và sửa được khi gặp bug. Tự gõ code không phải ưu tiên.
- **Claude viết code, tôi nắm kế hoạch và input/output** (thay cho cách "tôi tự viết, Claude review"):
  - Claude đưa **ticket** ngắn: bối cảnh nghiệp vụ, yêu cầu, tiêu chí hoàn thành, và **kế hoạch** (các bước, sơ đồ các hàm gọi nhau).
  - Claude **viết toàn bộ** code và test, tự kiểm tra (`pytest`, `mypy --strict`, `ruff`) trước khi báo xong.
  - Claude **tóm tắt từng hàm**: làm gì, input, output, lỗi có thể ném ra. Ngắn gọn; chỉ giải thích sâu bên trong khi tôi hỏi hoặc khi là khái niệm mới.
  - Tôi đọc lại, hỏi chỗ chưa rõ và quyết định các lựa chọn thiết kế.
- **Cuối mỗi ticket có hai phần ngắn:**
  - **Điểm cốt lõi:** 3–5 quyết định quan trọng trong code, mỗi cái kèm "nếu làm sai thì triệu chứng là gì".
  - **Bắt bug:** Claude đưa một triệu chứng như ngoài thực tế (log, báo cáo, test đỏ), tôi chỉ ra nguyên nhân và chỗ cần sửa bằng lời, không cần gõ code. Claude không đưa sẵn đáp án, chỉ gợi ý chỗ cần xem; tôi trả lời xong mới giải thích.
- **Cheat sheet Python** ngắn (khoảng 5 phút đọc, dạng text chia theo chủ đề, không dùng bảng) trước mỗi ticket; phần còn lại tôi tự tra khi cần.
- **Không học lại thứ đã biết** (logic, API design, DB, DI, validation). Chỉ giảng kỹ khi gặp mô hình tư duy thật sự mới (event loop của asyncio, GIL, descriptor...), lúc đó giảng bằng sơ đồ trước rồi mới hỏi.
- **Quiz "bẫy Python"**: chỉ dùng cho các hành vi dễ sai (mutable default, closure late binding, `is` vs `==`, block event loop...); gom khoảng 5 câu một lượt, tôi trả lời một lần.
- Tooling như project thật ngay từ đầu: `ruff` (lint + format), `mypy --strict`, `pytest`.
- Ví dụ lấy từ bối cảnh đại lý xe (Car, khách hàng, giá, tồn kho, hồ sơ, báo giá).
- Khi tôi nói **"Học tiếp lộ trình"**: xem phần Tiến độ, nhắc ngắn việc còn lại của tuần, rồi đưa ticket tiếp theo kèm kế hoạch (hoặc làm tiếp ticket đang dở).
- Cuối mỗi buổi: cập nhật **Nhật ký** (dòng mới nhất ở trên, ngay dưới tiêu đề bảng Nhật ký; 3 điều ghi nhớ), tick Tiến độ, hỏi trước khi commit + push.

## Môi trường
- Ubuntu, `uv` (cài ở user), Python 3.13 do uv quản lý.
- Repo `~/hoc-python` (GitHub `thanhnd1503/python-learn`), có `.venv`. Dev deps: `mypy` (thêm `ruff`, `pytest` khi bắt đầu ticket 1).
- Bài cũ: `buoi01/` … `buoi10/`. Từ tuần 3, mỗi ticket/project một thư mục (ví dụ `tuan03/`), Project 1 có thư mục riêng.
- Chạy code: `uv run python <file>`; kiểm tra: `uv run mypy --strict <path>`, `uv run ruff check`, `uv run pytest`.

## Lịch học (từ 21/12/2026: không học cuối tuần)
- Thứ 2–5: 19:00–21:00 học (2 giờ), 21:00–21:45 tiếng Anh (thứ 4: LeetCode). Thứ 6, 7, CN nghỉ. Khoảng 8 giờ 45/tuần.
- Một buổi 2 giờ: 5' cheat sheet/nhắc lại → khoảng 100' làm ticket (Claude viết code, tôi đọc và hỏi) → 15' điểm cốt lõi + bắt bug + Nhật ký + commit.
- Thứ 5: thêm 10' ghi chú tuần (một điều đã học, nguyên liệu cho blog/phỏng vấn).
- LeetCode: 2 bài/tuần (thứ 4 và thứ 5), tự giải, Claude chỉ review và gợi ý tối ưu.

## Lộ trình Giai đoạn 1 · Python + LLM nền tảng
Kết quả cuối giai đoạn: API FastAPI có gọi LLM, structured output, test, chạy bằng Docker.
Lộ trình gốc 12 tuần (mốc xong Project 1 cuối 02/2027) đã được **nén còn khoảng 8 tuần** (23/12/2026): rút gọn phần Python/backend vốn là thế mạnh, dồn thời gian cho LLM và Giai đoạn 2 (RAG + agent + eval).

| Tuần (lịch mới) | Nội dung | Đầu ra | Thay cho tuần gốc |
|---|---|---|---|
| 1–2 ✅ | Python cốt lõi | 5 bài LeetCode + CLI đọc CSV | 1–2 |
| 3 (23–31/12) | Advanced Python trong một bài thực tế: exception, generator, context manager, decorator, async/await, asyncio, `httpx` | Script async đồng bộ tồn kho từ nhiều API + ghi chú giải thích event loop của asyncio | 3–4 |
| 4–5 | FastAPI + Pydantic v2 + SQLAlchemy 2.0 async + Alembic + PostgreSQL (docker-compose) | Khung Project 1: CRUD khách hàng/xe/hồ sơ; ghi chú khác biệt PostgreSQL so với MySQL | 5–8 |
| 6–7 | LLM: token, chi phí, gọi API, streaming, structured output bằng Pydantic, xử lý lỗi LLM (timeout, retry, sai schema), bộ eval nhỏ | Pipeline trích xuất hồ sơ của Project 1 | 9–10 |
| 8 | pytest + mock LLM, Dockerfile + compose, README, Clean Architecture | **Project 1 hoàn chỉnh** (mục tiêu giữa 02/2027) | 11–12 |

Project 1: trích xuất thông tin từ hồ sơ khách hàng (email/báo giá/hợp đồng xe → LLM trích tên khách, mẫu xe, giá, ngày thành JSON có schema → PostgreSQL → API tra cứu).
Song song: LeetCode 2 bài/tuần (LeetCode 75, bằng Python); mỗi tuần ghi lại một điều đã học.
Nguyên tắc từ lộ trình gốc: chậm thì giảm phạm vi, **không bỏ project, không bỏ eval**. Cuối mỗi tháng tự hỏi: đã làm ra gì chạy được, đang chậm ở đâu, tháng sau bỏ bớt gì.

## Tiến độ: Giai đoạn 1 · Tuần 4–5 (khung Project 1), từ 29/12/2026
Thư mục `project1/` (package `dealer`, uv workspace member, dùng chung `.venv`). Lệnh chạy **trong `project1/`**: `docker compose up -d --wait`, `uv run uvicorn dealer.main:create_app --factory --reload`, `uv run pytest`, `uv run mypy src tests`. PostgreSQL ở cổng **5433** (5432 đã có project khác), DB `dealer` (dev) và `dealer_test` (pytest).

- [x] Ticket 4: docker-compose PostgreSQL, FastAPI `create_app` + `lifespan`, `Settings` (pydantic-settings, `SecretStr`, chỉ nhận `postgresql+asyncpg`), `GET /health` (200/503, timeout), `GET /version` (tôi tự viết); 11 test
- [ ] Ticket 5: model SQLAlchemy 2.0 async cho Khách hàng, Xe, Hồ sơ + migration đầu tiên bằng Alembic (**đang dở 31/12**: code + 22 test xong, đã giải thích code; còn trả lời câu "Bắt bug" cuối `project1/TICKET_5.md`, rồi ghi Nhật ký)
- [ ] Ticket 6: API CRUD (schema Pydantic v2, phân trang, lỗi 404/409), test trên DB test
- [ ] Ticket 7: ghi chú khác biệt PostgreSQL so với MySQL + bắt bug cả tuần
- [ ] LeetCode: 0/2

Tuần 3 (xong 28/12/2026): generator, custom exception, context manager, async/await, `httpx`, `@retry`, `Semaphore`, `TaskGroup`; 63 test; ghi chú `tuan03/EVENT_LOOP.md`; quiz 2/5; LeetCode 643, 1456.

Tuần 1–2 (xong 21/12/2026): kiểu dữ liệu, comprehension, function, class, dataclass, module/package, 5 bài LeetCode, CLI `buoi06/cli.py`.

Để sau (đã ghi nhận): tiền dùng `Decimal` hoặc số nguyên thay vì float (Project 1); bucket sort cho Top K Frequent; ticket 2: `parse_page` ép kiểu (`str()`/`int()`) thay vì kiểm tra kiểu → làm bằng Pydantic tuần 4–5, đếm request phía client thay vì dùng `api.calls` của server giả.

## Nhật ký
| Ngày | Đã làm | Ghi nhớ |
|---|---|---|
| 30/12/2026 | **Ticket 4** khung Project 1 (`project1/`): PostgreSQL bằng docker compose (cổng 5433), FastAPI `create_app` + `lifespan`, `Settings` bằng pydantic-settings, `/health` 200/503, tự viết `/version`. Học uvicorn/ASGI, đọc lỗi theo status code, bắt bug `.env` | uvicorn là server lo mạng và event loop, FastAPI là app; mỗi request là một coroutine nên `async def` không được gọi code chặn (dùng `asyncpg`); 422 = input sai (đọc `loc`/`msg`), 500 = code lỗi (traceback trong terminal uvicorn, đọc từ dưới lên), 503 = phụ thuộc hỏng (xem `WARNING`); `env_file=".env"` tính từ thư mục đang chạy lệnh, production dùng biến môi trường thật |
| 28/12/2026 | Quiz bẫy Python, LeetCode 643 và 1456 (sliding window), bắt bug deadline/`Semaphore`. Đổi cách học: Claude viết code, tôi nắm cốt lõi và tập bắt bug. **Xong tuần 3.** | `lambda`/`def` chỉ cất công thức, thân hàm chạy khi có `()` và lúc đó mới tìm giá trị biến; gọi hàm async thiếu `await` chỉ nhận coroutine nên `if` luôn đúng; generator đọc một lần là cạn, lần sau rỗng mà không báo lỗi. Sliding window: cộng phần vào, trừ phần ra, không tính lại từ đầu |
| 28/12/2026 | **Ticket 3** (Claude viết, tôi đọc lại): `tuan03/test_inventory_sync.py` 22 test cho `@retry`, `fetch_page`, `fetch_all`, `sync_all`, `stock_by_brand`; thêm `_sleep` vào `inventory_sync.py` để test không chờ thật; ghi chú `tuan03/EVENT_LOOP.md` | Tham số của decorator (`@retry(attempts=ATTEMPTS)`) được đọc một lần lúc import nên monkeypatch hằng số sau đó không có tác dụng, còn hằng số dùng trong thân hàm thì có; test giới hạn đồng thời phải so `peak == 2`, không phải `<= 2`, vì chạy tuần tự cũng lọt; asyncio là đồng thời trên một luồng: chờ I/O bằng thư viện chặn thì dùng `asyncio.to_thread`, nặng CPU thì dùng nhiều process vì có GIL |
| 25/12/2026 | **Ticket 2** `tuan03/inventory_sync.py`: `@retry` async có backoff + jitter (giữ chữ ký bằng `ParamSpec`), `TransientError`/`PermanentError`, `Semaphore`, deadline mỗi nhà cung cấp, `TaskGroup`, Ctrl+C thoát gọn. Song song 8,0s so với tuần tự 14,4s | `await` chỉ nhường quyền khi thứ được chờ thật sự phải đợi (MockTransport + `time.sleep` thì không bao giờ nhường); `asyncio.timeout` chỉ gửi lệnh hủy, lệnh hủy có tác dụng ở lần nhường kế tiếp, nên code chặn làm hỏng cả timeout (mazda-hp treo 30s vẫn ok, nhà khác timeout oan); timeout mỗi lần thử nằm trong `@retry`, deadline tổng nằm ngoài, deadline tính sau khi có chỗ trong `Semaphore` |
| 23/12/2026 | Setup ruff + pytest + mypy strict; **Ticket 1** `tuan03/feed_report.py`: generator đọc feed 1 triệu dòng (2,3s, 27MB), `InvalidRowError` có số dòng, `timer` (`@contextmanager` + class), CLI `--errors-out`; 41 test | Lỗi có thể **yield như giá trị** (`FeedRow \| InvalidRowError`) để generator không chết; muốn bắt `csv.Error` từng dòng phải dùng `while True` + `next()` vì `for` không bắt lỗi giữa chừng; `errors="replace"` biến byte hỏng thành `\ufffd` mà không báo, phải tự kiểm tra; `int()` nhận cả `"1_000"` và chữ số không phải ASCII |
| 23/12/2026 | Buổi 10: exception (`try/except/else/finally`, `raise`, custom exception kế thừa `Exception`). **Đổi cách học sang ticket + code review, nén Giai đoạn 1 còn khoảng 8 tuần.** | Python có nhiều nhánh `except` theo loại lỗi (TS chỉ một `catch` + `instanceof`), có thêm `else` khi không lỗi; `finally` chạy cả khi đã `return`; lỗi nghiệp vụ nên là class riêng (`OutOfStockError(Exception)`) như `NotFoundException` bên NestJS |
| 22/12/2026 | Buổi 9: type hints không được kiểm tra khi chạy, `mypy` (`uv add --dev mypy`), thu hẹp kiểu `str \| None`, `mypy --strict` trên CLI, `__all__` | Python chạy cả khi sai kiểu (`"1000" * 2` → `"10001000"`), muốn kiểm tra phải chạy `mypy` như `tsc`; `if x is None: return ...` thu hẹp kiểu như `strictNullChecks`; mypy kiểm tra kiểu chứ không kiểm tra nội dung dữ liệu (`row["make"]` lọt qua), dữ liệu từ ngoài cần validate lúc chạy (Pydantic, tuần 5–6) |
| 21/12/2026 | Buổi 8: LeetCode Top K Frequent Elements; CLI lọc hãng không phân biệt hoa thường (`find_by_brand`). **Xong tuần 1–2.** | `sorted(..., key=lambda x: ..., reverse=True)`: `key` trả về "điểm" của 1 phần tử, không phải hàm so sánh 2 phần tử như TS; `lambda` = arrow function một dòng; `dict.values()` chỉ lấy value, `list(d)` lấy key; sửa logic ở service (`find_by_brand`) chứ không ở controller (`cli.py`), `.lower()` cả hai vế |
| 18/12/2026 | Buổi 7: LeetCode Group Anagrams (dict chữ ký → list từ) | `sorted(chuỗi)` trả về **list** ký tự, ghép lại bằng `"".join(...)` (chuỗi nối đứng trước, ngược TS); gom nhóm: `if key not in d: d[key] = []` rồi `d[key].append(x)` (có thể dùng `setdefault`); `dict.values()` chưa phải list, bọc `list(...)`, và dict giữ thứ tự thêm vào |
| 17/12/2026 | Buổi 6 · phần 3: `argparse` (`add_argument`, `type=int`, `default`, `--help`), hoàn thành CLI `buoi06/cli.py` | Tham số dòng lệnh đều là chuỗi trong `sys.argv`, `type=int` tự đổi kiểu và tự báo lỗi; `--min-stock` thành `args.min_stock`, không có `default` thì là `None`; so với None dùng `is` / `is not`, tách logic (`filter_cars`) khỏi argparse như service khỏi controller |
| 16/12/2026 | Buổi 6: `with open(...)`, `Path(__file__).parent`, `csv.DictReader`, hàm `load_cars` (CSV → `list[Car]`) | `DictReader` trả mỗi dòng là dict, value **toàn chuỗi**, phải tự `int(...)`; `"1000" + "5"` nối chuỗi, còn `"1000" + 5` báo `TypeError` (Python không tự ép kiểu); sai tên key/field chỉ lộ ra lúc chạy (`KeyError`), sau này dùng `mypy` để bắt sớm |
| 15/12/2026 | Buổi 5: LeetCode Valid Anagram (đếm bằng dict rồi trừ dần) | `or` dừng sớm như `\|\|` của TS, nên `char not in counts or counts[char] == 0` không bị `KeyError`; `dict.get(key, 0)` thay cho `?? 0`; có sẵn `collections.Counter` |
| 15/12/2026 | Buổi 4: module, `import` / `from ... import`, `__name__ == "__main__"`, package + `__init__.py`, import tương đối `.models` | Module chỉ chạy 1 lần rồi được cache, import lại không chạy lại; `from x import Y` không copy: sửa bên trong object thì cả hai tên thấy, gán lại thì không; trong package dùng `.models`, ngoài package dùng `dealership.models` (dấu `.` thay `/`), lỗi import lộ ra ngay ở dòng import lúc chạy |
| 14/12/2026 | Buổi 3: class (`__init__`, `self`, `__repr__`, guard clause), `@dataclass`, `field(default_factory=list)` | `b = a` không copy, cùng 1 object (`is`); class thường `==` so object, dataclass `==` so field; default list/dict trong dataclass dùng `default_factory` |
| 10/12/2026 | Buổi 2 · phần 2: tham số mặc định, keyword arg, `*args`, `**kwargs` | Không dùng list/dict làm giá trị mặc định (dùng `None`); args/kwargs chia theo cách gọi (có tên hay không), không theo kiểu giá trị; tiền không dùng float |
| 10/12/2026 | Buổi 2 · phần 1: tuple, unpacking, set, Contains Duplicate | Chỉ raise khi hàm không có kết quả hợp lý; trả thẳng biểu thức bool; vòng lặp có thể dừng sớm |
| 10/12/2026 | Buổi 1: uv + Python 3.13, list comprehension, đếm bằng dict, Two Sum | `in` với list là O(n), với dict/set là O(1); slicing tạo bản sao |
