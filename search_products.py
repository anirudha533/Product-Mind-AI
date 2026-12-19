import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Search the NovaTech product catalogue.")
    parser.add_argument("query", help="Full or partial product name")
    args = parser.parse_args()
    query = args.query.strip().casefold()
    if not query:
        parser.error("Enter a product name to search.")

    catalogue = Path(__file__).with_name("products.json")
    with catalogue.open(encoding="utf-8") as file:
        products = json.load(file)

    matches = [product for product in products if query in product["name"].casefold()]
    if not matches:
        print(f"No products found for {args.query!r}.")
        return

    for product in matches:
        print(f'{product["name"]} ({product["category"]}) - {product["description"]}')


if __name__ == "__main__":
    main()
