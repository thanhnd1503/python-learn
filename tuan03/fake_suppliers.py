"""API tồn kho giả lập của 5 nhà cung cấp, dùng cho ticket 2.

Cách dùng:
    api = FakeSupplierAPI()
    async with httpx.AsyncClient(transport=api.transport) as client:
        r = await client.get("https://toyota-hn.supplier.test/inventory", params={"page": 1})

Mỗi nhà cung cấp có "tính cách" riêng (xem PROFILES). Kết quả tất định theo seed:
cùng seed và cùng thứ tự gọi trong một nhà cung cấp thì ra cùng kết quả.

Lưu ý: MockTransport KHÔNG áp dụng timeout của httpx (timeout do transport thật thực thi),
nên muốn cắt request bị treo phải dùng asyncio.timeout().
"""

import asyncio
import random
import time
from collections import Counter
from dataclasses import dataclass

import httpx

__all__ = ["BASE_URL", "PROFILES", "FakeSupplierAPI", "SupplierProfile", "supplier_url"]

BASE_URL = "https://{name}.supplier.test"
ITEMS_PER_PAGE = 50


@dataclass(frozen=True, slots=True)
class SupplierProfile:
    brand: str
    pages: int
    latency: float  # giây cho mỗi request (dao động ±20%)
    fail_rate: float = 0.0  # tỉ lệ lỗi tạm thời: 503 hoặc mất kết nối
    always_fail: bool = False  # luôn trả 500
    hang_on_page: int | None = None  # trang này treo 30 giây


PROFILES: dict[str, SupplierProfile] = {
    "toyota-hn": SupplierProfile("Toyota", pages=3, latency=0.1),
    "honda-sg": SupplierProfile("Honda", pages=2, latency=0.8),
    "vinfast": SupplierProfile("VinFast", pages=4, latency=0.2, fail_rate=0.4),
    "kia-dn": SupplierProfile("Kia", pages=1, latency=0.1, always_fail=True),
    "mazda-hp": SupplierProfile("Mazda", pages=3, latency=0.1, hang_on_page=2),
}


def supplier_url(name: str) -> str:
    return BASE_URL.format(name=name) + "/inventory"


class FakeSupplierAPI:
    """Giữ transport và đếm số request mỗi nhà cung cấp nhận được (`calls`)."""

    def __init__(
        self,
        seed: int = 42,
        profiles: dict[str, SupplierProfile] | None = None,
        blocking: bool = False,
    ) -> None:
        self.profiles = PROFILES if profiles is None else profiles
        self.blocking = blocking  # True: ngủ bằng time.sleep, để thử chặn event loop
        self.calls: Counter[str] = Counter()
        self._rngs = {name: random.Random(f"{seed}-{name}") for name in self.profiles}
        self.transport = httpx.MockTransport(self._handle)

    async def _sleep(self, seconds: float) -> None:
        if self.blocking:
            time.sleep(seconds)
        else:
            await asyncio.sleep(seconds)

    async def _handle(self, request: httpx.Request) -> httpx.Response:
        name = request.url.host.split(".")[0]
        profile = self.profiles.get(name)
        if profile is None or request.url.path != "/inventory":
            return httpx.Response(404, json={"error": "not found"})
        self.calls[name] += 1
        rng = self._rngs[name]

        try:
            page = int(request.url.params.get("page", "1"))
        except ValueError:
            return httpx.Response(400, json={"error": "page phải là số nguyên"})
        if not 1 <= page <= profile.pages:
            return httpx.Response(404, json={"error": f"không có trang {page}"})

        await self._sleep(profile.latency * rng.uniform(0.8, 1.2))

        if page == profile.hang_on_page:
            await self._sleep(30)
        if profile.always_fail:
            return httpx.Response(500, json={"error": "internal error"})
        if rng.random() < profile.fail_rate:
            if rng.random() < 0.5:
                return httpx.Response(503, json={"error": "service unavailable"})
            raise httpx.ConnectError("mất kết nối tới nhà cung cấp", request=request)

        items = [
            {
                "sku": f"{name.upper()}-{page:02}{i:03}",
                "brand": profile.brand,
                "model": f"{profile.brand} M{rng.randint(1, 9)}",
                "price": rng.randrange(300, 3000) * 1_000_000,
                "stock": rng.randint(0, 20),
            }
            for i in range(ITEMS_PER_PAGE)
        ]
        next_page = page + 1 if page < profile.pages else None
        return httpx.Response(200, json={"items": items, "next_page": next_page})
