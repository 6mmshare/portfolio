from scraper import parse_list_page, write_excel, Product

SAMPLE = """
<article class="product_pod">
  <h3><a href="a-book_1/index.html" title="A Book">A Book</a></h3>
  <p class="star-rating Four"></p>
  <p class="price_color">£12.50</p>
  <p class="instock availability">In stock</p>
</article>
"""


def test_parse_list_page():
    items = parse_list_page(SAMPLE, "https://books.toscrape.com/catalogue/page-1.html")
    assert len(items) == 1
    p = items[0]
    assert p.title == "A Book"
    assert p.price_gbp == 12.5
    assert p.rating == 4
    assert p.in_stock
    assert p.url == "https://books.toscrape.com/catalogue/a-book_1/index.html"


def test_write_excel(tmp_path):
    out = tmp_path / "x.xlsx"
    write_excel([Product("T", 9.99, 5, True, "u")], str(out))
    import openpyxl
    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames == ["Products", "Summary"]
    assert wb["Products"]["A2"].value == "T"
