# Event loop của asyncio

## Trả lời phỏng vấn trong 2 phút: "asyncio chạy song song thật không?"

> Không. asyncio chạy **đồng thời** (concurrent), không **song song** (parallel): chỉ có một luồng, mỗi thời điểm chỉ một task chạy code Python. Nó nhanh vì **thời gian chờ** (mạng, database, timer) được chồng lên nhau: task này chờ thì task khác chạy.
>
> Ví dụ tôi từng đo: đồng bộ tồn kho từ 5 nhà cung cấp, chạy lần lượt hết khoảng 14 giây, chạy đồng thời hết 8 giây, đúng bằng nhà chậm nhất.
>
> Điều kiện là không ai được chặn luồng đó. Khi tôi thay `asyncio.sleep` bằng `time.sleep`, tổng thời gian lên 32 giây, timeout cũng mất tác dụng, và hai nhà cung cấp không liên quan bị báo timeout oan. Vì vậy thư viện chặn thì đưa sang thread bằng `asyncio.to_thread`, còn việc nặng CPU thì đưa sang process khác vì có GIL.

## 1. Event loop là gì, chạy trên mấy luồng?

Là một vòng lặp chạy trên **một luồng**. Nó giữ danh sách task sẵn sàng chạy, và danh sách thứ đang được chờ (socket, timer).

```
        ┌────────────────── 1 luồng ──────────────────┐
        │                                             │
        ▼                                             │
  lấy task sẵn sàng ──► chạy tới khi task phải chờ ───┤
        ▲                (hoặc chạy xong)             │
        │                                             │
        └── socket có dữ liệu / timer tới giờ? ◄──────┘
            đưa task tương ứng về hàng sẵn sàng
```

Loop **không giành lại quyền** được. Task đang chạy phải tự nhường, nếu không thì mọi thứ khác đứng yên, kể cả timer của timeout.

## 2. Vì sao `--max-concurrency 5` hết 8,0 giây, còn `1` hết khoảng 14 giây?

Thời gian từng nhà cung cấp gần như không đổi, chỉ khác cách cộng lại (đo ngày 28/12/2026):

```
toyota-hn 0,3s │ honda-sg 1,5s │ vinfast 1,5s │ kia-dn 2,2s │ mazda-hp 8,0s (treo, chạm deadline)

concurrency 1:  TỔNG các nhà        = 0,3 + 1,5 + 1,5 + 2,2 + 8,0 ≈ 13,5s
concurrency 5:  nhà CHẬM NHẤT       = 8,0s
```

Hôm 25/12 đo được 14,4 giây. Chênh nhau vì độ trễ khi retry có jitter ngẫu nhiên.

Không request nào nhanh hơn, chỉ là chờ cùng lúc. Nếu 8 giây đó là tính toán CPU thì asyncio không giúp được gì.

## 3. `await` nhường quyền khi nào?

`await` **không tự động nhường**. Nó chỉ nhường khi thứ được chờ **thật sự chưa xong**.

- **Có nhường:** `asyncio.sleep(1)`, đọc socket chưa có dữ liệu, `Semaphore` hết chỗ, `Event` chưa bật.
- **Không nhường:** `await` một hàm `async def` mà bên trong không chờ gì, ví dụ chỉ tính toán hoặc gọi `time.sleep`; `Semaphore` còn chỗ.

`await f()` chạy thẳng vào trong `f`, như gọi hàm thường. Quyền chỉ được trả về loop khi đi tới một chỗ chờ thật ở tận bên trong.

`await asyncio.sleep(0)` là trường hợp đặc biệt: không chờ gì, nhưng cố ý nhường một lượt.

## 4. Thí nghiệm `--blocking`

Server giả dùng `time.sleep` thay cho `asyncio.sleep`. Timeline thật với `--max-concurrency 3`:

```
 0,00 →  0,29  toyota-hn  3 trang chạy một mạch
 0,29 →  1,82  honda-sg   2 trang chạy một mạch
 1,82 →  2,03  vinfast    trang 1 lỗi 503 → chờ retry 0,15s   ← nhường thật
 2,03 →  2,13  kia-dn     trang 1 lỗi 500 → chờ retry 0,16s   ← nhường thật
 2,13 → 32,47  mazda-hp   3 trang, trang 2 treo 30s           ← CHIẾM LUỒNG
32,47          vinfast, kia-dn bị hủy: "quá deadline 8s"
```

**Vì sao lên 32 giây?** `time.sleep` giữ luồng nên không còn thời gian chờ nào chồng lên nhau, mọi thứ thành tuần tự, và 30 giây treo của mazda-hp bị tính đủ. Đổi sang `--max-concurrency 5` vẫn là 32,47 giây.

**Vì sao vinfast và kia-dn timeout oan?** Chúng chỉ định nghỉ khoảng 0,15 giây rồi thử lại. Nhưng mazda-hp giữ luồng tới giây 32, nên khi loop chạy lại thì cả timer retry lẫn timer deadline đều đã quá giờ. Deadline gửi lệnh hủy trước khi task kịp chạy tiếp, nên cả hai bị hủy dù mới gửi 1 request.

**Vì sao mazda-hp, thủ phạm, lại ok?** `asyncio.timeout` không ngắt được code đang chạy. Nó chỉ hẹn một timer, và timer cần loop mới chạy được. mazda-hp không nhường lần nào từ đầu tới cuối, nên cả timeout 2 giây lẫn deadline 8 giây đều không có cơ hội hủy nó.

**Bài học:** một chỗ chặn làm hỏng **cả chương trình**, và lỗi hiện ra ở chỗ vô can. Thấy timeout hàng loạt thì nghi ngờ có code chặn. Chạy `asyncio.run(..., debug=True)` để asyncio cảnh báo những đoạn giữ luồng quá 0,1 giây.

## 5. Bắt buộc phải dùng code chặn thì sao?

**Chờ I/O bằng thư viện không có bản async:** đưa sang luồng khác.

```python
data = await asyncio.to_thread(old_client.get_inventory, "mazda-hp")
```

Ba lần `time.sleep(1)`: gọi trực tiếp trong hàm async hết 3,0 giây, qua `to_thread` hết 1,0 giây.

Lưu ý: hủy task hay timeout chỉ làm ta **thôi chờ**, còn luồng kia vẫn chạy tới hết. Vì vậy vẫn nên đặt timeout của chính thư viện đó.

**Việc nặng CPU:** `to_thread` không giúp nhanh hơn. GIL là khóa chỉ cho **một luồng chạy code Python tại một thời điểm**; khi chờ I/O thì khóa được nhả, khi tính toán thì không chia nhau được. Muốn song song thật thì dùng nhiều process, mỗi process có GIL riêng:

```python
with ProcessPoolExecutor() as pool:
    result = await asyncio.get_running_loop().run_in_executor(pool, heavy_function, data)
```

Ba lần cùng một vòng lặp tính tổng: tuần tự 0,75 giây, `to_thread` 0,91 giây, 3 process 0,29 giây.

Ngoại lệ: một số thư viện viết bằng C (như NumPy) nhả GIL khi tính toán, nên dùng thread vẫn có thể nhanh hơn. Python 3.13 cũng có bản dựng riêng không GIL, nhưng bản mặc định vẫn có.

## Chọn nhanh

- Chờ I/O, có thư viện async → `await`
- Chờ I/O, chỉ có thư viện chặn → `asyncio.to_thread`
- Nặng CPU → `ProcessPoolExecutor`
