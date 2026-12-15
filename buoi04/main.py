import inventory
from inventory import has_stock, STOCK

print(f"[main] __name__ = {__name__}")
print(has_stock("VF9"))

inventory.STOCK["VF9"] = 0
print(has_stock("VF9"))
print(STOCK["VF9"])
