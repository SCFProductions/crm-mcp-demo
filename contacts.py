"""The data layer: reads, searches and adds contacts in a CSV file.

This file knows nothing about MCP or AI. It is ordinary Python, so it is easy
to test. In step 3 we replace the CSV parts (read_all and _append) with Google
Sheets, and the rest stays the same.
"""

import csv
import re
import threading
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

FIELDS = ["name", "company", "email"]

# Legal forms say nothing about which company it is, so search ignores them.
LEGAL_FORMS = {"bv", "nv", "vof", "gmbh", "ltd", "llc", "inc"}

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class ContactError(Exception):
    """A problem we want to explain to the AI, such as an invalid email."""


def normalize(text: str) -> str:
    """Make text comparable: 'Café Zuid B.V.' becomes 'cafe zuid'."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace(".", "")
    words = re.findall(r"\w+", text)
    return " ".join(w for w in words if w not in LEGAL_FORMS)


class ContactBook:
    def __init__(self, path: Path, max_adds: int = 5, per_seconds: int = 60):
        self.path = Path(path)
        self.max_adds = max_adds
        self.per_seconds = per_seconds
        self._recent_adds: list[float] = []
        # Two requests can arrive at once. The lock makes "check for a
        # duplicate, then add" happen as one step, so both can't slip through.
        self._lock = threading.Lock()

    def read_all(self) -> list[dict]:
        with self.path.open(newline="", encoding="utf-8") as f:
            return [{k: row[k] for k in FIELDS} for row in csv.DictReader(f)]

    def search(self, query: str, limit: int = 20) -> dict:
        """Return matching contacts, best matches first."""
        q = query.strip().lower()
        nq = normalize(query)
        # Without this check, an empty search would return the whole list.
        if len(nq) < 2:
            raise ContactError("Search needs at least 2 letters or digits.")

        exact, similar = [], []
        for row in self.read_all():
            names = [normalize(row["name"]), normalize(row["company"])]
            if any(nq in n for n in names) or q in row["email"].lower():
                exact.append(row)
            # Catches small differences: 'Logistics' and 'Logistiek'.
            elif any(SequenceMatcher(None, nq, n).ratio() > 0.8 for n in names):
                similar.append(row)

        matches = exact + similar
        return {
            "total_matches": len(matches),
            "contacts": matches[:limit],
            # Tells the AI when it is not seeing everything.
            "more_available": len(matches) > limit,
        }

    def add(self, name: str, email: str, company: str = "") -> dict:
        """Add one contact after checking it. Returns the saved contact."""
        contact = {
            "name": " ".join(name.split()),
            "company": " ".join(company.split()),
            "email": email.strip().lower(),
        }
        self._validate(contact)

        with self._lock:
            for row in self.read_all():
                if row["email"].lower() == contact["email"]:
                    raise ContactError(
                        f"Not added: {contact['email']} already belongs to "
                        f"{row['name']}."
                    )
            self._check_add_limit()
            self._append(contact)
            self._recent_adds.append(time.monotonic())
        return contact

    def _validate(self, contact: dict) -> None:
        if not contact["name"]:
            raise ContactError("Not added: a name is required.")
        if not EMAIL_PATTERN.fullmatch(contact["email"]):
            raise ContactError("Not added: the email address is not valid.")
        for field, value in contact.items():
            if len(value) > 200:
                raise ContactError(f"Not added: {field} is too long.")
            # Spreadsheets run text that starts with these as a formula.
            if value.startswith(("=", "+", "-", "@")):
                raise ContactError(
                    f"Not added: {field} can't start with '{value[0]}'."
                )

    def _check_add_limit(self) -> None:
        """Blocks bulk changes made by calling 'add' many times."""
        cutoff = time.monotonic() - self.per_seconds
        self._recent_adds = [t for t in self._recent_adds if t > cutoff]
        if len(self._recent_adds) >= self.max_adds:
            raise ContactError(
                f"Not added: the limit is {self.max_adds} new contacts per "
                f"{self.per_seconds} seconds. Bulk changes are not allowed."
            )

    def _append(self, contact: dict) -> None:
        # If someone edited the file by hand, the last line may not be closed.
        needs_newline = not self.path.read_bytes().endswith(b"\n")
        with self.path.open("a", newline="", encoding="utf-8") as f:
            if needs_newline:
                f.write("\n")
            csv.DictWriter(f, FIELDS, lineterminator="\n").writerow(contact)
