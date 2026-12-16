import csv
from pathlib import Path

CSV_PATH = Path(__file__).parent / "cars.csv"

with open(CSV_PATH, encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)
    rows = list(reader)

print(len(rows))  # (A)
print(rows[0])  # (B)
print(rows[0]["price"] + rows[0]["stock"])  # (C)
