# Ticket 3: Test cho đồng bộ async + ghi chú về event loop

## Cheat sheet

**Chạy test async**
- pytest không tự chạy được hàm `async def test_...`. Cần cài plugin: `uv add --dev pytest-asyncio`.
- Trong `pyproject.toml`, thêm `[tool.pytest.ini_options]` với `asyncio_mode = "auto"`. Từ đó mọi `async def test_...` được chạy tự động, không cần đánh dấu từng hàm.
- Fixture cũng có thể là `async def`, và dùng `yield` để dọn dẹp sau test:
  ```python
  @pytest.fixture
  async def client() -> AsyncIterator[httpx.AsyncClient]:
      async with httpx.AsyncClient(transport=...) as c:
          yield c
  ```

**Giả lập server riêng cho từng test**
- `httpx.MockTransport(handler)` nhận một hàm `handler(request) -> httpx.Response`. Mỗi test tự viết handler nhỏ cho đúng tình huống mình cần, ví dụ "lần 1 trả 503, lần 2 trả 200", thay vì dùng `FakeSupplierAPI` với dữ liệu ngẫu nhiên.
- Handler có thể là `async def`, bên trong `await asyncio.sleep(...)` để giả lập độ trễ.
- Đếm số lần gọi hoặc ghi lại các request bằng một list nằm ngoài handler (closure).

**Test nhanh, không phải chờ thật**
- `monkeypatch.setattr(module, "TEN", giá_trị)` thay tạm một hằng số hoặc một hàm trong module, và tự trả lại như cũ sau test.
- Thay `asyncio.sleep` bằng một hàm giả để ghi lại các giá trị độ trễ mà không phải chờ. Cẩn thận: thay `asyncio.sleep` ở cấp module `asyncio` là thay cho **mọi nơi** dùng nó, kể cả bên trong handler giả lập của bạn.
- Decorator `@retry(attempts=ATTEMPTS, ...)` đọc giá trị `ATTEMPTS` **một lần lúc import**. monkeypatch hằng số này sau đó thì không có tác dụng gì. Đây là gợi ý về khả năng test được của cách thiết kế hiện tại.

**Kiểm tra lỗi và kiểm tra song song**
- `with pytest.raises(TransientError):` dùng được bên trong `async def test_...`, bọc quanh `await ...`.
- Muốn chứng minh `Semaphore` hoạt động, cho handler tăng một biến đếm khi bắt đầu và giảm khi kết thúc, rồi ghi lại giá trị lớn nhất mà biến đó đạt được.

## Phần A: Test cho Ticket 2

File `tuan03/test_inventory_sync.py`. Phải bao phủ được các tình huống sau. Đặt tên test và chia test thế nào là do bạn.

1. **`@retry`**
   - Thành công ngay lần đầu thì chỉ gọi 1 lần.
   - Lỗi tạm thời 2 lần rồi thành công thì gọi 3 lần và trả về đúng kết quả.
   - Hết lượt thử thì ném lại **chính** lỗi cuối cùng.
   - Lỗi không nằm trong `retry_on` thì ném ra ngay, không thử lại.
   - Độ trễ giữa các lần thử tăng theo lũy thừa và nằm trong khoảng jitter đã thiết kế.
   - `CancelledError` không bị thử lại.
2. **`fetch_page`**
   - 503 và mất kết nối được coi là `TransientError`.
   - 404 được coi là `PermanentError` và **chỉ gửi 1 request**.
   - JSON sai cấu trúc được coi là `PermanentError`.
   - Request bị treo được coi là timeout.
3. **`fetch_all`**: đi đúng theo `next_page`. Một trang hỏng thì cả nhà cung cấp hỏng.
4. **`sync_all`**
   - Một nhà cung cấp lỗi thì các nhà còn lại vẫn ok, và thứ tự kết quả giữ đúng như đầu vào.
   - Số request chạy cùng lúc không bao giờ vượt quá `max_concurrency`.
   - Nhà cung cấp vượt deadline được báo là timeout.
5. **`stock_by_brand`**: chỉ cộng tồn kho của các nhà cung cấp ok.

**Tiêu chí hoàn thành**
- `uv run pytest` đạt toàn bộ, và **cả bộ test của tuần 3 chạy xong dưới 3 giây**. Không test nào được chờ thật tới timeout 2 giây hay deadline 8 giây.
- Test không phụ thuộc vào may rủi: chạy 10 lần đều cho cùng kết quả.
- Nếu để đạt được hai yêu cầu trên mà phải sửa `inventory_sync.py`, ví dụ cho phép truyền cấu hình vào thay vì dùng hằng số, thì cứ sửa. Ghi lại ngắn gọn bạn đã đổi gì và vì sao.

## Phần B: Ghi chú về event loop

File `tuan03/EVENT_LOOP.md`, khoảng 1 trang, viết cho chính bạn đọc lại khi đi phỏng vấn. Phải trả lời được các câu sau, dùng số liệu thật của Ticket 2:

1. Event loop là gì, chạy trên mấy luồng? Vẽ sơ đồ bằng chữ cũng được.
2. Vì sao `--max-concurrency 5` hết 8,0 giây còn `--max-concurrency 1` hết 14,4 giây?
3. `await` nhường quyền chạy khi nào, và khi nào thì **không** nhường?
4. Thí nghiệm `--blocking`: vì sao tổng thời gian lên 32 giây, vì sao `vinfast` và `kia-dn` timeout oan, và vì sao `mazda-hp` lại ok? (Timeline bạn phân tích hôm 25/12 đã là khung cho câu này.)
5. Gặp code bắt buộc phải chặn, ví dụ một thư viện không có bản async, thì xử lý thế nào? Tự tra `asyncio.to_thread`. Còn việc nặng về CPU thì sao? Tự tra từ khóa "GIL", chỉ cần 2–3 câu.

**Tiêu chí hoàn thành:** đọc lại sau 1 tháng vẫn hiểu, và có thể dùng để trả lời câu phỏng vấn "asyncio chạy song song thật không?" trong 2 phút.

## Ngoài phạm vi
- Đạt 100% coverage.
- Test tốc độ (benchmark).
- Viết lại `feed_report.py`.
