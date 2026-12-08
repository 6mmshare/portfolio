"""Product catalog scraper -> formatted Excel report.

Demo target: https://books.toscrape.com (a public sandbox site built for
scraping practice). The same structure adapts to most paginated catalogs:
change LIST_URL and the parse_* functions.

Usage:
    python scraper.py                 # all pages
    python scraper.py --pages 5       # first 5 pages
    python scraper.py --out books.xlsx
"""
from __future__ import annotations

import argparse
import time
from collections import Counter
from dataclasses import dataclass, asdict
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BASE = "https://books.toscrape.com/"
LIST_URL = BASE + "catalogue/page-{n}.html"
RATING = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
HEADERS = {"User-Agent": "portfolio-demo-scraper/1.0"}


@dataclass
class Product:
    title: str
    price_gbp: float
    rating: int
    in_stock: bool
    url: str


def fetch(session: requests.Session, url: str, retries: int = 3) -> str | None:
    """GET with retries and backoff. Returns None on 404 (end of pages)."""
    for attempt in range(1, retries + 1):
        try:
            r = session.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            r.encoding = "utf-8"
            return r.text
        except requests.RequestException:
            if attempt == retries:
                raise
            time.sleep(attempt * 1.5)
    return None


def parse_list_page(html: str, page_url: str) -> list[Product]:
    soup = BeautifulSoup(html, "html.parser")
    items = []
    for card in soup.select("article.product_pod"):
        a = card.select_one("h3 a")
        price_text = card.select_one(".price_color").get_text(strip=True)
        rating_cls = card.select_one("p.star-rating")["class"]
        rating = next((RATING[c] for c in rating_cls if c in RATING), 0)
        stock = card.select_one(".availability").get_text(strip=True)
        items.append(
            Product(
                title=a["title"],
                price_gbp=float(price_text.lstrip("£Â")),
                rating=rating,
                in_stock="In stock" in stock,
                url=urljoin(page_url, a["href"]),
            )
        )
    return items


def scrape(max_pages: int | None = None, delay: float = 0.2) -> list[Product]:
    session = requests.Session()
    results: list[Product] = []
    n = 1
    while max_pages is None or n <= max_pages:
        url = LIST_URL.format(n=n)
        html = fetch(session, url)
        if html is None:
            break
        page_items = parse_list_page(html, url)
        if not page_items:
            break
        results.extend(page_items)
        print(f"page {n}: {len(page_items)} items (total {len(results)})")
        n += 1
        time.sleep(delay)  # be polite to the server
    return results


HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")


def _style_header(ws, ncols: int) -> None:
    for col in range(1, ncols + 1):
        c = ws.cell(row=1, column=col)
        c.fill, c.font = HEADER_FILL, HEADER_FONT
        c.alignment = Alignment(horizontal="center")
    ws.freeze_panes = "A2"


def write_excel(products: list[Product], path: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Products"
    cols = ["Title", "Price (GBP)", "Rating (1-5)", "In stock", "URL"]
    ws.append(cols)
    for p in products:
        d = asdict(p)
        ws.append([d["title"], d["price_gbp"], d["rating"],
                   "Yes" if d["in_stock"] else "No", d["url"]])
    _style_header(ws, len(cols))
    for row in ws.iter_rows(min_row=2, min_col=2, max_col=2):
        row[0].number_format = "£#,##0.00"
    for i, w in enumerate([60, 12, 12, 10, 70], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.auto_filter.ref = ws.dimensions

    # Summary sheet
    s = wb.create_sheet("Summary")
    s.append(["Metric", "Value"])
    prices = [p.price_gbp for p in products] or [0]
    s.append(["Products scraped", len(products)])
    s.append(["Average price (GBP)", round(sum(prices) / len(prices), 2)])
    s.append(["Cheapest (GBP)", min(prices)])
    s.append(["Most expensive (GBP)", max(prices)])
    s.append(["In stock", sum(p.in_stock for p in products)])
    s.append([])
    s.append(["Rating", "Count"])
    counts = Counter(p.rating for p in products)
    for r in range(5, 0, -1):
        s.append([f"{r} stars", counts.get(r, 0)])
    _style_header(s, 2)
    for cell in (s["A8"], s["B8"]):
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
    s.column_dimensions["A"].width = 24
    s.column_dimensions["B"].width = 14
    wb.save(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pages", type=int, default=None, help="max pages (default: all)")
    ap.add_argument("--out", default="products.xlsx")
    args = ap.parse_args()
    t0 = time.time()
    products = scrape(args.pages)
    write_excel(products, args.out)
    print(f"Saved {len(products)} products to {args.out} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
