"""
Populate the database with sample data:
  - 6 categories
  - 12 authors
  - 22 books (with book_authors links)
  - 10 members
  - 30 loans
"""
import datetime
import sys
from app.database import SessionLocal, engine
from app.models import Author, Book, Category, Loan, Member  # noqa: F401 — registers all models
from app.models.book import book_authors
from app.models.loan import LoanStatus
from app.database import Base

Base.metadata.create_all(bind=engine)

db = SessionLocal()


def seed():
    if db.query(Category).count():
        print("Database already seeded. Skipping.")
        sys.exit(0)

    # ── Categories ────────────────────────────────────────────────────────────
    cats = [
        Category(name="Fiction",        description="Literary and genre fiction"),
        Category(name="Non-Fiction",    description="Factual and informational works"),
        Category(name="Science",        description="Natural and applied sciences"),
        Category(name="History",        description="Historical accounts and biographies"),
        Category(name="Philosophy",     description="Ethics, logic, and metaphysics"),
        Category(name="Technology",     description="Computing, software, and engineering"),
    ]
    db.add_all(cats)
    db.flush()
    fic, nonfic, sci, hist, phil, tech = cats

    # ── Authors ───────────────────────────────────────────────────────────────
    authors = [
        Author(first_name="George",    last_name="Orwell",      bio="British novelist and essayist."),
        Author(first_name="Yuval",     last_name="Harari",      bio="Israeli public intellectual."),
        Author(first_name="Frank",     last_name="Herbert",     bio="American science-fiction author."),
        Author(first_name="Ursula",    last_name="Le Guin",     bio="American author of speculative fiction."),
        Author(first_name="Carl",      last_name="Sagan",       bio="American astronomer and author."),
        Author(first_name="Stephen",   last_name="Hawking",     bio="Theoretical physicist and cosmologist."),
        Author(first_name="Leonard",   last_name="Mlodinow",    bio="American physicist, co-author of The Grand Design."),
        Author(first_name="Nassim",    last_name="Taleb",       bio="Lebanese-American risk analyst."),
        Author(first_name="Hannah",    last_name="Arendt",      bio="German-American political theorist."),
        Author(first_name="Richard",   last_name="Feynman",     bio="American theoretical physicist."),
        Author(first_name="Donald",    last_name="Knuth",       bio="Computer scientist and mathematician."),
        Author(first_name="Martin",    last_name="Fowler",      bio="Software engineering author."),
    ]
    db.add_all(authors)
    db.flush()
    orwell, harari, herbert, leguin, sagan, hawking, mlodinow, taleb, arendt, feynman, knuth, fowler = authors

    # ── Books ─────────────────────────────────────────────────────────────────
    books_data = [
        # Fiction
        dict(title="Nineteen Eighty-Four",          isbn="9780451524935", category=fic,    published_year=1949, total_copies=5, available_copies=3, authors_=[orwell]),
        dict(title="Animal Farm",                   isbn="9780451526342", category=fic,    published_year=1945, total_copies=4, available_copies=4, authors_=[orwell]),
        dict(title="Dune",                          isbn="9780441013593", category=fic,    published_year=1965, total_copies=3, available_copies=2, authors_=[herbert]),
        dict(title="Dune Messiah",                  isbn="9780593098233", category=fic,    published_year=1969, total_copies=2, available_copies=2, authors_=[herbert]),
        dict(title="The Left Hand of Darkness",     isbn="9780441478125", category=fic,    published_year=1969, total_copies=3, available_copies=1, authors_=[leguin]),
        dict(title="The Dispossessed",              isbn="9780061054884", category=fic,    published_year=1974, total_copies=2, available_copies=2, authors_=[leguin]),
        # Non-Fiction
        dict(title="Sapiens",                       isbn="9780062316097", category=nonfic, published_year=2011, total_copies=6, available_copies=4, authors_=[harari]),
        dict(title="Homo Deus",                     isbn="9780062464316", category=nonfic, published_year=2015, total_copies=4, available_copies=3, authors_=[harari]),
        dict(title="21 Lessons for the 21st Century", isbn="9780525512172", category=nonfic, published_year=2018, total_copies=3, available_copies=2, authors_=[harari]),
        dict(title="The Black Swan",                isbn="9781400063512", category=nonfic, published_year=2007, total_copies=3, available_copies=3, authors_=[taleb, harari]),
        dict(title="Antifragile",                   isbn="9780812979688", category=nonfic, published_year=2012, total_copies=2, available_copies=1, authors_=[taleb]),
        dict(title="The Origins of Totalitarianism",isbn="9780156701532", category=hist,   published_year=1951, total_copies=2, available_copies=2, authors_=[arendt]),
        # Science
        dict(title="Cosmos",                        isbn="9780345539434", category=sci,    published_year=1980, total_copies=4, available_copies=3, authors_=[sagan]),
        dict(title="Pale Blue Dot",                 isbn="9780345376596", category=sci,    published_year=1994, total_copies=3, available_copies=2, authors_=[sagan]),
        dict(title="A Brief History of Time",       isbn="9780553380163", category=sci,    published_year=1988, total_copies=5, available_copies=4, authors_=[hawking]),
        dict(title="The Grand Design",              isbn="9780553805376", category=sci,    published_year=2010, total_copies=3, available_copies=3, authors_=[hawking, mlodinow]),
        dict(title="Surely You're Joking, Mr. Feynman!", isbn="9780393316049", category=sci, published_year=1985, total_copies=4, available_copies=2, authors_=[feynman]),
        # Technology
        dict(title="The Art of Computer Programming Vol. 1", isbn="9780201896831", category=tech, published_year=1968, total_copies=2, available_copies=1, authors_=[knuth]),
        dict(title="Refactoring",                   isbn="9780201485677", category=tech,   published_year=1999, total_copies=3, available_copies=3, authors_=[fowler, knuth]),
        dict(title="Patterns of Enterprise Application Architecture", isbn="9780321127426", category=tech, published_year=2002, total_copies=2, available_copies=2, authors_=[fowler]),
        # Philosophy
        dict(title="The Human Condition",           isbn="9780226025988", category=phil,   published_year=1958, total_copies=2, available_copies=2, authors_=[arendt]),
        dict(title="QED: The Strange Theory of Light and Matter", isbn="9780691125756", category=sci, published_year=1985, total_copies=3, available_copies=3, authors_=[feynman]),
    ]

    books = []
    for bd in books_data:
        authors_ = bd.pop("authors_")
        b = Book(**bd)
        b.authors = authors_
        db.add(b)
        books.append(b)
    db.flush()

    # ── Members ───────────────────────────────────────────────────────────────
    base_date = datetime.date(2023, 1, 1)
    members = [
        Member(name="Alice Johnson",   email="alice@example.com",   phone="555-0101", membership_date=base_date,                        is_active=True),
        Member(name="Bob Smith",       email="bob@example.com",     phone="555-0102", membership_date=base_date + datetime.timedelta(30),  is_active=True),
        Member(name="Carol White",     email="carol@example.com",   phone="555-0103", membership_date=base_date + datetime.timedelta(60),  is_active=True),
        Member(name="David Brown",     email="david@example.com",   phone="555-0104", membership_date=base_date + datetime.timedelta(90),  is_active=True),
        Member(name="Eva Martinez",    email="eva@example.com",     phone="555-0105", membership_date=base_date + datetime.timedelta(120), is_active=True),
        Member(name="Frank Lee",       email="frank@example.com",   phone="555-0106", membership_date=base_date + datetime.timedelta(150), is_active=True),
        Member(name="Grace Kim",       email="grace@example.com",   phone="555-0107", membership_date=base_date + datetime.timedelta(180), is_active=True),
        Member(name="Henry Chen",      email="henry@example.com",   phone="555-0108", membership_date=base_date + datetime.timedelta(210), is_active=True),
        Member(name="Iris Patel",      email="iris@example.com",    phone="555-0109", membership_date=base_date + datetime.timedelta(240), is_active=True),
        Member(name="James Wilson",    email="james@example.com",   phone="555-0110", membership_date=base_date + datetime.timedelta(270), is_active=False),
    ]
    db.add_all(members)
    db.flush()

    # ── Loans ─────────────────────────────────────────────────────────────────
    today = datetime.date(2026, 5, 15)

    def loan(member, book, days_ago, duration=14, returned=False, overdue=False):
        ld = today - datetime.timedelta(days=days_ago)
        dd = ld + datetime.timedelta(days=duration)
        rd = dd if returned else None
        if returned:
            st = LoanStatus.returned
        elif overdue:
            st = LoanStatus.overdue
        else:
            st = LoanStatus.active
        return Loan(member_id=member.id, book_id=book.id, loan_date=ld, due_date=dd, return_date=rd, status=st)

    (
        b1984, b_animal, b_dune, b_dune2, b_lhod, b_disp,
        b_sap, b_homo, b_21, b_black, b_anti, b_origins,
        b_cosmos, b_pale, b_brief, b_grand, b_feyn,
        b_art, b_refac, b_patterns, b_human, b_qed
    ) = books

    a, bob, carol, david, eva, frank, grace, henry, iris, james = members

    loans = [
        # Alice – avid reader
        loan(a,     b1984,    60,  returned=True),
        loan(a,     b_sap,    30,  returned=True),
        loan(a,     b_dune,   10),
        loan(a,     b_cosmos,  5,  overdue=False),
        # Bob
        loan(bob,   b_animal, 45,  returned=True),
        loan(bob,   b_brief,  20,  returned=True),
        loan(bob,   b_homo,    8),
        # Carol
        loan(carol, b_lhod,   90,  returned=True),
        loan(carol, b_black,  50,  returned=True),
        loan(carol, b_refac,  15),
        loan(carol, b_qed,     3),
        # David
        loan(david, b_dune2,  40,  returned=True),
        loan(david, b_anti,   25,  overdue=True),
        loan(david, b_art,    12),
        # Eva
        loan(eva,   b_disp,   70,  returned=True),
        loan(eva,   b_21,     35,  returned=True),
        loan(eva,   b_grand,   6),
        # Frank
        loan(frank, b_origins,55,  returned=True),
        loan(frank, b_pale,   20,  overdue=True),
        loan(frank, b_patterns,9),
        # Grace
        loan(grace, b_human,  30,  returned=True),
        loan(grace, b_feyn,   18,  returned=True),
        loan(grace, b_cosmos,  4),
        # Henry
        loan(henry, b_1984 := b1984, 100, returned=True),
        loan(henry, b_sap,    60,  returned=True),
        loan(henry, b_art,    22,  overdue=True),
        # Iris
        loan(iris,  b_dune,   80,  returned=True),
        loan(iris,  b_brief,  14,  returned=True),
        loan(iris,  b_homo,    7),
        # James (inactive) — historical loans only
        loan(james, b_animal, 200, returned=True),
    ]
    db.add_all(loans)
    db.commit()
    print(f"Seeded: {len(cats)} categories, {len(authors)} authors, {len(books)} books, "
          f"{len(members)} members, {len(loans)} loans.")


if __name__ == "__main__":
    try:
        seed()
    finally:
        db.close()
