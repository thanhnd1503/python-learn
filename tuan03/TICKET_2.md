# Ticket 2: Đồng bộ tồn kho từ nhiều nhà cung cấp bằng async

## Trước khi code: event loop chạy thế nào

asyncio chạy **một luồng duy nhất**. Event loop giữ một hàng đợi các coroutine đang chờ chạy. Tại mỗi thời điểm chỉ có **một** coroutine chạy. Nó chạy cho tới khi gặp `await` một thứ chưa có kết quả ngay (mạng, `asyncio.sleep`). Lúc đó nó nhường lại quyền chạy cho loop, và loop chuyển sang coroutine khác.

```
thời gian ─────────────────────────────────────────────────────▶

toyota  ██░░░░░░░░██░░░░░░░░██                ██ = đang chạy code Python
honda   ··██░░░░░░░░░░░░░░░░░░░░░░██          ░░ = đang await mạng (không tốn CPU)
vinfast ····██░░░░░░░░██░░░░░░░░██            ·· = chờ tới lượt
         ▲
         loop chỉ chạy một khối ██ tại một lúc, nhưng các khối ░░ chồng lên nhau
```

Tổng thời gian xấp xỉ bằng nhà cung cấp **chậm nhất**, không phải tổng thời gian của tất cả. Lý do: phần chờ mạng chồng lên nhau.

Có hai điều dễ sai:
- **Gọi coroutine không phải là chạy nó.** `fetch(x)` chỉ tạo ra một coroutine object. Phải `await` nó, hoặc đưa vào `gather` hay `create_task`, thì nó mới chạy.
- **Code chặn làm treo cả loop.** `time.sleep`, `requests.get`, hoặc vòng lặp CPU dài không nhường quyền. Mọi coroutine khác phải đứng chờ, vì loop chỉ được chuyển việc tại `await`.

## Cheat sheet

**Coroutine và chạy**
- `async def f(): ...` định nghĩa coroutine. Gọi `f()` thì nhận về coroutine object, chưa chạy gì cả.
- `asyncio.run(main())` là điểm vào duy nhất từ code đồng bộ. Hàm này tạo loop, chạy `main`, rồi đóng loop.
- `await x` dừng coroutine hiện tại cho tới khi `x` có kết quả, và trong lúc đó loop chạy việc khác.

**Chạy song song**
- `await asyncio.gather(*coros)` chạy tất cả cùng lúc và trả về list kết quả theo **đúng thứ tự truyền vào**.
- Mặc định, một coroutine lỗi thì `gather` ném lỗi đó ra ngay, còn các coroutine khác vẫn chạy tiếp ở nền.
- `gather(..., return_exceptions=True)` trả exception như một phần tử trong list kết quả, không ném ra.
- `async with asyncio.TaskGroup() as tg: tg.create_task(...)` là cách mới hơn. Một task lỗi thì các task còn lại bị hủy, và mọi lỗi được gom vào `ExceptionGroup` (bắt bằng `except*`).
- `asyncio.Semaphore(n)` + `async with sem:` giới hạn tối đa n coroutine cùng chạy đoạn code đó.

**Timeout và hủy**
- `async with asyncio.timeout(2):` quá 2 giây thì hủy đoạn bên trong và ném `TimeoutError` (lỗi có sẵn của Python).
- Khi bị hủy, `asyncio.CancelledError` xuất hiện tại dòng `await` đang chờ. Lỗi này kế thừa `BaseException`, nên `except Exception` không bắt được nó. Đừng nuốt nó.

**httpx**
- `async with httpx.AsyncClient(transport=..., timeout=...) as client:` mở một client dùng chung cho mọi request, có connection pool. Không tạo client mới cho mỗi request.
- `r = await client.get(url, params={"page": 1})`, sau đó `r.status_code`, `r.json()`.
- `r.raise_for_status()` ném `httpx.HTTPStatusError` khi gặp mã 4xx hoặc 5xx. `e.response.status_code` cho biết mã lỗi.
- Lỗi mạng (mất kết nối, timeout của transport) là các lớp con của `httpx.TransportError`.

**Decorator cho hàm async, có kiểu đúng**
- Decorator là hàm nhận vào một hàm và trả về một hàm mới. Decorator có tham số (`@retry(attempts=3)`) là hàm trả về decorator, tức là ba tầng hàm lồng nhau.
- `functools.wraps(func)` giữ lại tên và docstring của hàm gốc.
- Để mypy hiểu hàm sau khi bọc vẫn có cùng tham số và kiểu trả về, dùng cú pháp generic của Python 3.12+:
  ```python
  def retry[**P, R](...) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
  ```
  Ở đây `**P` đại diện cho toàn bộ danh sách tham số và `R` là kiểu trả về. Bên trong, hàm bọc là `async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R`.
- Backoff: lần thử thứ k chờ `base * 2**k`, cộng thêm jitter `random.uniform(0, base)`. Jitter giúp nhiều client không thử lại cùng một lúc.

## Bối cảnh

Đại lý lấy tồn kho từ 5 nhà cung cấp qua HTTP API. Mỗi tối cần một job đồng bộ chạy nhanh và chịu được nhà cung cấp chậm, lỗi chập chờn hoặc chết hẳn. Một nhà cung cấp hỏng không được làm hỏng cả job.

API giả lập có sẵn trong `tuan03/fake_suppliers.py` (đọc docstring và `PROFILES` trong file):
- `GET https://{name}.supplier.test/inventory?page=N` trả về `{"items": [...], "next_page": N+1 hoặc null}`.
- Mỗi item có các trường `sku, brand, model, price, stock`.
- `toyota-hn` nhanh. `honda-sg` chậm (khoảng 0,8 giây mỗi trang). `vinfast` lỗi chập chờn (503 hoặc mất kết nối, khoảng 40%). `kia-dn` luôn trả 500. `mazda-hp` treo ở trang 2.
- Dùng bằng `httpx.AsyncClient(transport=FakeSupplierAPI().transport)`. Thuộc tính `api.calls` đếm số request mỗi nhà cung cấp nhận được.
- **MockTransport bỏ qua timeout của httpx**, nên phải tự cắt bằng `asyncio.timeout`. Với API thật, nên đặt cả hai.

Setup: `uv add httpx`.

## Yêu cầu

1. **`@retry` decorator** cho hàm async:
   - Có tham số: số lần thử, độ trễ gốc, các loại lỗi được thử lại.
   - Backoff lũy thừa + jitter.
   - Hết số lần thử thì ném lại lỗi cuối cùng.
   - Chỉ thử lại **lỗi tạm thời**: lỗi mạng, 5xx, timeout. **Không** thử lại 4xx. Bạn tự nghĩ cách để decorator phân biệt được hai loại này.
   - mypy phải giữ đúng chữ ký: gọi sai tham số hàm đã bọc thì mypy phải báo lỗi.
2. **Lấy một trang** có `@retry` và timeout cho mỗi request.
3. **Lấy hết một nhà cung cấp**: đi theo `next_page` cho tới hết. Cách trả về (list, hoặc async generator `async for`) do bạn chọn, và ghi lý do.
4. **Đồng bộ tất cả**:
   - Chạy song song mọi nhà cung cấp, giới hạn đồng thời bằng `Semaphore`. Tham số `max_concurrency` mặc định là 3.
   - Mỗi nhà cung cấp có thời hạn tổng (deadline), tính cả các lần retry.
   - Nhà cung cấp lỗi thì ghi nhận lỗi, các nhà cung cấp khác vẫn chạy tiếp.
   - Chọn `gather(return_exceptions=True)` hay `TaskGroup` là quyết định của bạn, và ghi lý do.
5. **Báo cáo**: mỗi nhà cung cấp in trạng thái (ok/lỗi + lý do ngắn), số item, số request đã gửi, thời gian. Cuối cùng in tồn kho theo hãng (chỉ tính nhà cung cấp ok) và tổng thời gian.
6. **CLI**: `uv run python tuan03/inventory_sync.py [--max-concurrency N] [--seed S]`.

## Tiêu chí hoàn thành

- Với `--max-concurrency 5`, tổng thời gian xấp xỉ thời gian của nhà cung cấp chậm nhất (deadline của `mazda-hp`), không phải tổng thời gian. Với `--max-concurrency 1` thì thời gian xấp xỉ tổng. Ghi lại hai con số này.
- `kia-dn` báo lỗi sau đúng số lần thử. `mazda-hp` báo timeout, không treo 30 giây. Ít nhất một lần chạy có `vinfast` thành công nhờ retry: xem `api.calls` lớn hơn số trang.
- Ctrl+C khi đang chạy thì thoát gọn, không in một chuỗi dài traceback.
- `mypy --strict` sạch, bao gồm cả decorator.
- **Thí nghiệm** (nguyên liệu cho ghi chú của Ticket 3): chạy với `FakeSupplierAPI(blocking=True)` rồi ghi lại tổng thời gian thay đổi ra sao, và giải thích theo sơ đồ ở đầu file.

## Ngoài phạm vi
- Test (Ticket 3).
- Ghi vào DB.
- Validate dữ liệu item bằng Pydantic (tuần 4–5).
