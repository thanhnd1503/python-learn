def normalize_brand(brand: str | None) -> str:
    if brand is None:
        return ""
    return brand.lower()


print(normalize_brand("VinFast"))
print(normalize_brand(None))
