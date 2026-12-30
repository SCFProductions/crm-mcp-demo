"""Tests for the rules. Every test uses its own temporary file."""

import pytest

from contacts import ContactBook, ContactError


@pytest.fixture
def book(tmp_path):
    path = tmp_path / "contacts.csv"
    path.write_text(
        "name,company,email\n"
        "Jan Bakker,Bakker Logistiek B.V.,jan@bakker.example\n"
        "Lucas Visser,Café Zuid,lucas@cafezuid.example\n",
        encoding="utf-8",
    )
    return ContactBook(path)


@pytest.mark.parametrize(
    "query, expected",
    [
        ("jan bakker", "Jan Bakker"),  # capitals
        ("cafe zuid", "Lucas Visser"),  # accents
        ("Bakker Logistiek BV", "Jan Bakker"),  # legal form
        ("Bakker Logistics", "Jan Bakker"),  # small spelling difference
        ("lucas@cafezuid.example", "Lucas Visser"),  # email
    ],
)
def test_search_finds(book, query, expected):
    assert book.search(query)["contacts"][0]["name"] == expected


def test_search_without_match(book):
    assert book.search("Philips")["total_matches"] == 0


@pytest.mark.parametrize("query", ["", "  ", "a", "@", "B.V."])
def test_search_refuses_queries_that_match_everything(book, query):
    with pytest.raises(ContactError):
        book.search(query)


def test_search_says_when_results_are_cut_off(book):
    result = book.search("example", limit=1)
    assert len(result["contacts"]) == 1
    assert result["more_available"] is True


def test_add_and_find_again(book):
    book.add("Lisa  Bakker", "Lisa@Example.com", "Bakker")
    assert book.search("lisa bakker")["contacts"][0] == {
        "name": "Lisa Bakker",
        "company": "Bakker",
        "email": "lisa@example.com",
    }


def test_add_refuses_duplicate_email(book):
    with pytest.raises(ContactError, match="already belongs to Jan Bakker"):
        book.add("J. Bakker", "JAN@bakker.example")
    assert len(book.read_all()) == 2


@pytest.mark.parametrize(
    "name, email",
    [
        ("", "a@b.example"),
        ("Lisa", "not-an-email"),
        ("Lisa", "a@b.example, c@d.example"),
        ('=IMPORTXML("http://bad.example")', "a@b.example"),
        ("x" * 201, "a@b.example"),
    ],
)
def test_add_refuses_bad_input(book, name, email):
    with pytest.raises(ContactError):
        book.add(name, email)
    assert len(book.read_all()) == 2


def test_add_blocks_bulk_changes(book):
    for i in range(5):
        book.add(f"Person {i}", f"p{i}@test.example")
    with pytest.raises(ContactError, match="Bulk changes"):
        book.add("Person 6", "p6@test.example")
    assert len(book.read_all()) == 7


def test_add_after_file_was_edited_by_hand(book):
    book.path.write_text(book.path.read_text("utf-8").rstrip("\n"), "utf-8")
    book.add("Lisa Bakker", "lisa@example.com")
    assert [r["name"] for r in book.read_all()][-2:] == ["Lucas Visser", "Lisa Bakker"]
