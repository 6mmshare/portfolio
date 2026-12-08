# Web Scraper → Formatted Excel Report

Scrapes a paginated product catalog and exports a clean, client-ready Excel file.

**Tested run:** 50 pages → 1,000 products in ~39 seconds. See [`sample_output.xlsx`](sample_output.xlsx).

## What it does
- Walks every page automatically and stops when there are no more pages
- Extracts title, price, rating, stock status and product URL
- Retries failed requests with backoff and waits politely between pages
- Writes an Excel file with two sheets:
  - **Products**: styled header, frozen top row, filters, currency format
  - **Summary**: count, average, min and max price, in-stock total, rating breakdown

## Run it
```bash
pip install -r requirements.txt
python scraper.py                  # all pages
python scraper.py --pages 5 --out books.xlsx
python -m pytest -q                # tests
```

## Adapting it to your site
The demo target is [books.toscrape.com](https://books.toscrape.com), a public sandbox built for scraping practice. To use it on another catalog, change `LIST_URL` and the selectors in `parse_list_page()`. It can also export CSV or Google Sheets, or run on a daily schedule.

> I only scrape public data, and I respect each site's terms and robots.txt.
