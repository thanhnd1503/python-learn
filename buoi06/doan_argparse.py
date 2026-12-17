import argparse

parser = argparse.ArgumentParser(description="Tra cứu tồn kho xe")
parser.add_argument("--brand", help="Lọc theo hãng xe")
parser.add_argument("--min-stock", type=int, default=0, help="Tồn kho tối thiểu")
args = parser.parse_args()

print(args)
print(args.brand, type(args.min_stock))
