import datetime
import pytest
from app.models.book import Book
from app.models.category import Category
from app.models.loan import Loan, LoanStatus
from app.models.member import Member

API_KEY = "test-key"
HEADERS = {"X-API-Key": API_KEY}


@pytest.fixture
def seed(db):
    category = Category(name="Fiction", description="Fiction books")
    db.add(category)
    db.flush()

    book = Book(
        title="Dune",
        isbn="123456",
        category_id=category.id,
        published_year=1965,
        total_copies=3,
        available_copies=3,
    )
    db.add(book)

    member = Member(
        name="Alice",
        email="alice@test.com",
        membership_date=datetime.date.today(),
        is_active=True,
    )
    db.add(member)
    db.commit()
    db.refresh(book)
    db.refresh(member)
    return {"book": book, "member": member}


def _borrow(client, member_id, book_id, due_date="2026-06-15"):
    return client.post(
        "/api/v1/loans/",
        json={"member_id": member_id, "book_id": book_id, "due_date": due_date},
        headers=HEADERS,
    )


# ── Borrow ────────────────────────────────────────────────────────────────────

def test_borrow_success(client, seed, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    r = _borrow(client, seed["member"].id, seed["book"].id)
    assert r.status_code == 201
    data = r.json()
    assert data["member_id"] == seed["member"].id
    assert data["book_id"] == seed["book"].id
    assert data["return_date"] is None
    assert data["status"] == "active"


def test_borrow_sets_loan_date_to_today(client, seed, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    r = _borrow(client, seed["member"].id, seed["book"].id)
    assert r.status_code == 201
    assert r.json()["loan_date"] == str(datetime.date.today())


def test_borrow_decrements_available_copies(client, seed, db, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    before = seed["book"].available_copies
    _borrow(client, seed["member"].id, seed["book"].id)
    db.refresh(seed["book"])
    assert seed["book"].available_copies == before - 1


def test_borrow_member_not_found(client, seed, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    r = _borrow(client, 99999, seed["book"].id)
    assert r.status_code == 404
    assert r.json()["detail"] == "Member not found"


def test_borrow_inactive_member_returns_400(client, seed, db, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    inactive = Member(
        name="Inactive",
        email="inactive@test.com",
        membership_date=datetime.date.today(),
        is_active=False,
    )
    db.add(inactive)
    db.commit()
    db.refresh(inactive)

    r = _borrow(client, inactive.id, seed["book"].id)
    assert r.status_code == 400
    assert r.json()["detail"] == "Member is not active"


def test_borrow_book_not_found(client, seed, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    r = _borrow(client, seed["member"].id, 99999)
    assert r.status_code == 404
    assert r.json()["detail"] == "Book not found"


def test_borrow_no_copies_available(client, seed, db, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    empty_book = Book(title="No Copies", isbn="NOCOPY", total_copies=1, available_copies=0)
    db.add(empty_book)
    db.commit()
    db.refresh(empty_book)

    r = _borrow(client, seed["member"].id, empty_book.id)
    assert r.status_code == 409
    assert r.json()["detail"] == "No copies available"


def test_borrow_requires_api_key(client, seed):
    r = client.post(
        "/api/v1/loans/",
        json={"member_id": seed["member"].id, "book_id": seed["book"].id, "due_date": "2026-06-15"},
    )
    assert r.status_code == 401


# ── Return ────────────────────────────────────────────────────────────────────

def test_return_success(client, seed, db, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    loan_id = _borrow(client, seed["member"].id, seed["book"].id).json()["id"]
    db.refresh(seed["book"])
    copies_after_borrow = seed["book"].available_copies

    r = client.post(f"/api/v1/loans/{loan_id}/return", headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "returned"
    assert data["return_date"] == str(datetime.date.today())

    db.refresh(seed["book"])
    assert seed["book"].available_copies == copies_after_borrow + 1


def test_return_already_returned_is_409(client, seed, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    loan_id = _borrow(client, seed["member"].id, seed["book"].id).json()["id"]
    client.post(f"/api/v1/loans/{loan_id}/return", headers=HEADERS)
    r = client.post(f"/api/v1/loans/{loan_id}/return", headers=HEADERS)
    assert r.status_code == 409
    assert r.json()["detail"] == "Loan already returned"


def test_return_loan_not_found(client, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    r = client.post("/api/v1/loans/99999/return", headers=HEADERS)
    assert r.status_code == 404


def test_return_caps_available_copies_at_total(client, seed, db, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    # Insert loan directly (bypasses available_copies decrement)
    loan = Loan(
        member_id=seed["member"].id,
        book_id=seed["book"].id,
        loan_date=datetime.date.today(),
        due_date=datetime.date.today() + datetime.timedelta(days=14),
        status=LoanStatus.active,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)

    client.post(f"/api/v1/loans/{loan.id}/return", headers=HEADERS)
    db.refresh(seed["book"])
    assert seed["book"].available_copies <= seed["book"].total_copies


# ── Delete guards ─────────────────────────────────────────────────────────────

def test_delete_member_with_active_loan_is_409(client, seed, db, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    loan = Loan(
        member_id=seed["member"].id,
        book_id=seed["book"].id,
        loan_date=datetime.date.today(),
        due_date=datetime.date.today() + datetime.timedelta(days=14),
        status=LoanStatus.active,
    )
    db.add(loan)
    db.commit()

    r = client.delete(f"/api/v1/members/{seed['member'].id}", headers=HEADERS)
    assert r.status_code == 409
    assert r.json()["detail"] == "Member has active loans"


def test_delete_member_with_no_loans_succeeds(client, seed, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    # seed member has no loans — deletion must succeed
    r = client.delete(f"/api/v1/members/{seed['member'].id}", headers=HEADERS)
    assert r.status_code == 204


def test_delete_book_with_active_loan_is_409(client, seed, db, monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    loan = Loan(
        member_id=seed["member"].id,
        book_id=seed["book"].id,
        loan_date=datetime.date.today(),
        due_date=datetime.date.today() + datetime.timedelta(days=14),
        status=LoanStatus.active,
    )
    db.add(loan)
    db.commit()

    r = client.delete(f"/api/v1/books/{seed['book'].id}", headers=HEADERS)
    assert r.status_code == 409
    assert r.json()["detail"] == "Book has active loans"
