from .models import Car
from .stock import total_stock, find_by_brand
# Bước 2: đưa load_cars ra "cửa chính" của package
from .loader import load_cars
