import pytest
from app.models.author import Author
from app.models.book import Book
from app.models.category import Category


@pytest.fixture
def search_seed(db):
    cat_fiction = Category(name="Fiction", description="Fiction")
    cat_science = Category(name="Science", description="Science")
    db.add_all([cat_fiction, cat_science])
    db.flush()

    author_orwell = Author(first_name="George", last_name="Orwell")
    author_sagan = Author(first_name="Carl", last_name="Sagan")
    db.add_all([author_orwell, author_sagan])
    db.flush()

    # available_copies=0 on Animal Farm is intentional — tests available_only filter
    b1 = Book(title="Nineteen Eighty-Four", isbn="SB001", category_id=cat_fiction.id, published_year=1949, total_copies=3, available_copies=3)
    b2 = Book(title="Animal Farm",           isbn="SB002", category_id=cat_fiction.id, published_year=1945, total_copies=2, available_copies=0)
    b3 = Book(title="Dune",                  isbn="SB003", category_id=cat_fiction.id, published_year=1965, total_copies=3, available_copies=3)
    b4 = Book(title="Cosmos",                isbn="SB004", category_id=cat_science.id, published_year=1980, total_copies=4, available_copies=4)
    b5 = Book(title="Pale Blue Dot",         isbn="SB005", category_id=cat_science.id, published_year=1994, total_copies=2, available_copies=2)
    db.add_all([b1, b2, b3, b4, b5])
    db.flush()

    b1.authors = [author_orwell]
    b2.authors = [author_orwell]
    b4.authors = [author_sagan]
    b5.authors = [author_sagan]
    db.commit()

    return {
        "books": [b1, b2, b3, b4, b5],
        "categories": {"fiction": cat_fiction, "science": cat_science},
        "authors": {"orwell": author_orwell, "sagan": author_sagan},
    }


# ── Response shape ────────────────────────────────────────────────────────────

def test_search_returns_paginated_shape(client, search_seed):
    r = client.get("/api/v1/books/search")
    assert r.status_code == 200
    data = r.json()
    for key in ("items", "page", "page_size", "total", "total_pages"):
        assert key in data


def test_search_no_filters_returns_all(client, search_seed):
    r = client.get("/api/v1/books/search")
    assert r.json()["total"] == 5


def test_search_items_embed_authors_and_category(client, search_seed):
    r = client.get("/api/v1/books/search?q=cosmos")
    item = r.json()["items"][0]
    assert "authors" in item and isinstance(item["authors"], list)
    assert "category" in item and item["category"] is not None


# ── q filter ─────────────────────────────────────────────────────────────────

def test_search_q_partial_match(client, search_seed):
    r = client.get("/api/v1/books/search?q=farm")
    data = r.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Animal Farm"


def test_search_q_case_insensitive(client, search_seed):
    lower = client.get("/api/v1/books/search?q=cosmos").json()["total"]
    upper = client.get("/api/v1/books/search?q=COSMOS").json()["total"]
    assert lower == upper == 1


def test_search_q_no_match_returns_empty(client, search_seed):
    r = client.get("/api/v1/books/search?q=zzznomatch")
    data = r.json()
    assert data["total"] == 0
    assert data["items"] == []


# ── Category / author filters ─────────────────────────────────────────────────

def test_search_category_filter(client, search_seed):
    cat_id = search_seed["categories"]["science"].id
    r = client.get(f"/api/v1/books/search?category_id={cat_id}")
    data = r.json()
    assert data["total"] == 2
    titles = {item["title"] for item in data["items"]}
    assert titles == {"Cosmos", "Pale Blue Dot"}


def test_search_author_filter_uses_mn_relationship(client, search_seed):
    orwell_id = search_seed["authors"]["orwell"].id
    r = client.get(f"/api/v1/books/search?author_id={orwell_id}")
    data = r.json()
    assert data["total"] == 2
    titles = {item["title"] for item in data["items"]}
    assert titles == {"Nineteen Eighty-Four", "Animal Farm"}


def test_search_available_only_excludes_zero_copies(client, search_seed):
    r = client.get("/api/v1/books/search?available_only=true")
    data = r.json()
    assert data["total"] == 4
    titles = {item["title"] for item in data["items"]}
    assert "Animal Farm" not in titles


# ── Published year range ──────────────────────────────────────────────────────

def test_search_published_after(client, search_seed):
    r = client.get("/api/v1/books/search?published_after=1960")
    data = r.json()
    assert data["total"] == 3
    assert all(item["published_year"] >= 1960 for item in data["items"])


def test_search_published_before(client, search_seed):
    r = client.get("/api/v1/books/search?published_before=1960")
    data = r.json()
    assert data["total"] == 2
    assert all(item["published_year"] <= 1960 for item in data["items"])


def test_search_published_range(client, search_seed):
    # Dune (1965) and Cosmos (1980)
    r = client.get("/api/v1/books/search?published_after=1960&published_before=1985")
    assert r.json()["total"] == 2


# ── Filter composition ────────────────────────────────────────────────────────

def test_search_multiple_filters_compose(client, search_seed):
    cat_id = search_seed["categories"]["fiction"].id
    orwell_id = search_seed["authors"]["orwell"].id
    # Fiction + Orwell + available → only 1984 (Animal Farm has 0 copies)
    r = client.get(
        f"/api/v1/books/search?category_id={cat_id}&author_id={orwell_id}&available_only=true"
    )
    data = r.json()
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Nineteen Eighty-Four"


# ── Pagination ────────────────────────────────────────────────────────────────

def test_search_pagination_page1(client, search_seed):
    r = client.get("/api/v1/books/search?page_size=2")
    data = r.json()
    assert data["total"] == 5
    assert data["total_pages"] == 3
    assert data["page"] == 1
    assert len(data["items"]) == 2


def test_search_pagination_page2(client, search_seed):
    r = client.get("/api/v1/books/search?page=2&page_size=2")
    data = r.json()
    assert data["page"] == 2
    assert len(data["items"]) == 2


def test_search_pagination_last_page_partial(client, search_seed):
    r = client.get("/api/v1/books/search?page=3&page_size=2")
    data = r.json()
    assert data["page"] == 3
    assert len(data["items"]) == 1  # 5 total, page 3 of page_size 2 = 1 item


def test_search_page_beyond_total_returns_empty_not_error(client, search_seed):
    r = client.get("/api/v1/books/search?page=9999")
    assert r.status_code == 200
    data = r.json()
    assert data["items"] == []
    assert data["total"] == 5  # total still reflects real count


# ── Sort ──────────────────────────────────────────────────────────────────────

def test_search_sort_title_asc(client, search_seed):
    r = client.get("/api/v1/books/search?sort_by=title&sort_order=asc")
    titles = [item["title"] for item in r.json()["items"]]
    assert titles == sorted(titles)


def test_search_sort_title_desc(client, search_seed):
    r = client.get("/api/v1/books/search?sort_by=title&sort_order=desc")
    titles = [item["title"] for item in r.json()["items"]]
    assert titles == sorted(titles, reverse=True)


def test_search_sort_published_year_asc(client, search_seed):
    r = client.get("/api/v1/books/search?sort_by=published_year&sort_order=asc")
    years = [item["published_year"] for item in r.json()["items"]]
    assert years == sorted(years)
