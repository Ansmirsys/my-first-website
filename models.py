"""Data models and regex helpers for the Book Discovery & Reading Companion."""

from __future__ import annotations

import html
import re
from dataclasses import asdict, dataclass, field
from datetime import date


class ValidationError(Exception):
    """Raised when user input or stored data is invalid."""

    def __init__(self, message: str, field_name: str | None = None):
        super().__init__(message)
        self.message = message
        self.field_name = field_name

    def to_dict(self) -> dict:
        return {"message": self.message, "field_name": self.field_name}

    @classmethod
    def from_dict(cls, data: dict) -> ValidationError:
        return cls(data.get("message", "Validation failed"), data.get("field_name"))


# ---------------------------------------------------------------------------
# Regex helpers
# ---------------------------------------------------------------------------

_ISBN_PREFIX = re.compile(r"^ISBN(?:-1[03])?:?\s*", re.IGNORECASE)
_ISBN_CHARS = re.compile(r"[0-9 \-]+[Xx]?")
_ISBN10 = re.compile(r"[0-9]{9}[0-9X]")
_ISBN13 = re.compile(r"97[89][0-9]{10}")
# Four digits (1400-2099) that are not part of a longer number
_YEAR = re.compile(r"(?<![0-9])(1[4-9][0-9]{2}|20[0-9]{2})(?![0-9])")
_HTML_TAG = re.compile(r"</?[A-Za-z][^<>]*>")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SPACES = re.compile(r"\s+")
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:!?])")
# Library catalogue leftovers, e.g. "Dune /" or "Emma :"
_TRAILING_JUNK = re.compile(r"[\s/:;,=]+$")
# Life dates after an author name, e.g. ", 1892-1973"
_AUTHOR_DATES = re.compile(r",?\s*\(?\b[0-9]{4}\s*-\s*(?:[0-9]{4})?\)?\.?$")


def _is_isbn10(isbn: str) -> bool:
    if not _ISBN10.fullmatch(isbn):
        return False
    total = sum((10 - i) * (10 if c == "X" else int(c)) for i, c in enumerate(isbn))
    return total % 11 == 0


def _is_isbn13(isbn: str) -> bool:
    if not _ISBN13.fullmatch(isbn):
        return False
    total = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(isbn))
    return total % 10 == 0


def validate_isbn(raw: str) -> str:
    """Return the ISBN without separators, or raise ValidationError."""
    if not isinstance(raw, str) or not raw.strip():
        raise ValidationError("Please enter an ISBN.", "isbn")

    text = _ISBN_PREFIX.sub("", raw.strip())
    if not _ISBN_CHARS.fullmatch(text):
        raise ValidationError(f"ISBN contains invalid characters: {raw!r}", "isbn")

    isbn = re.sub(r"[ \-]", "", text).upper()
    if len(isbn) not in (10, 13):
        raise ValidationError("An ISBN must have 10 or 13 characters.", "isbn")
    if not (_is_isbn10(isbn) or _is_isbn13(isbn)):
        raise ValidationError(f"Invalid ISBN (check digit or format): {raw!r}", "isbn")
    return isbn


def is_valid_isbn(raw: str) -> bool:
    try:
        validate_isbn(raw)
        return True
    except ValidationError:
        return False


def extract_year(value: object) -> int | None:
    """Get the first plausible year from values like 'c1965' or 'March 3, 1998'."""
    if value is None:
        return None
    latest = date.today().year + 1
    for match in _YEAR.finditer(str(value)):
        year = int(match.group(1))
        if year <= latest:
            return year
    return None


def clean_text(value: object) -> str:
    """Remove HTML, control characters, extra spaces and trailing separators."""
    if value is None:
        return ""
    text = html.unescape(str(value))
    text = _HTML_TAG.sub(" ", text)
    text = _CONTROL.sub(" ", text)
    text = _SPACES.sub(" ", text).strip()
    text = _SPACE_BEFORE_PUNCT.sub(r"\1", text)
    return _TRAILING_JUNK.sub("", text)


def clean_author(value: object) -> str:
    """Clean an author name and drop trailing life dates."""
    return clean_text(_AUTHOR_DATES.sub("", clean_text(value)))


def _clean_list(values: object, cleaner=clean_text) -> list[str]:
    """Accept a string or list; return cleaned, non-empty, unique strings."""
    if not values:
        return []
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, (list, tuple, set)):
        return []

    result, seen = [], set()
    for item in values:
        text = cleaner(item)
        if text and text.casefold() not in seen:
            seen.add(text.casefold())
            result.append(text)
    return result


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

@dataclass
class Book:
    title: str
    authors: list[str] = field(default_factory=list)
    first_publish_year: int | None = None
    subjects: list[str] = field(default_factory=list)
    page_count: int | None = None
    cover_url: str | None = None
    isbn: str | None = None
    work_key: str | None = None  # Open Library ID, e.g. "/works/OL45883W"

    def __post_init__(self):
        self.title = clean_text(self.title)
        if not self.title:
            raise ValidationError("A book must have a title.", "title")

        self.authors = _clean_list(self.authors, clean_author)
        self.subjects = _clean_list(self.subjects)
        self.first_publish_year = extract_year(self.first_publish_year)

        # Bad optional data from an API shouldn't discard the whole book
        try:
            pages = int(self.page_count)
            self.page_count = pages if pages > 0 else None
        except (TypeError, ValueError, OverflowError):
            self.page_count = None

        try:
            self.isbn = validate_isbn(self.isbn) if self.isbn else None
        except ValidationError:
            self.isbn = None

    @property
    def key(self) -> str:
        """Stable ID for the reading list and reading guides."""
        if self.work_key:
            return self.work_key
        if self.isbn:
            return f"isbn:{self.isbn}"
        return f"{self.title}|{', '.join(self.authors)}".casefold()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Book:
        if not isinstance(data, dict):
            raise ValidationError("Book data must be a dictionary.")
        return cls(
            title=data.get("title"),
            authors=data.get("authors"),
            first_publish_year=data.get("first_publish_year"),
            subjects=data.get("subjects"),
            page_count=data.get("page_count"),
            cover_url=data.get("cover_url"),
            isbn=data.get("isbn"),
            work_key=data.get("work_key"),
        )


@dataclass
class ReadingGuide:
    book_key: str  # matches Book.key
    summary: str
    reading_level: str = "Unknown"
    questions: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.book_key:
            raise ValidationError("A reading guide needs a book key.", "book_key")
        self.summary = clean_text(self.summary)
        if not self.summary:
            raise ValidationError("A reading guide needs a summary.", "summary")
        self.reading_level = clean_text(self.reading_level) or "Unknown"
        self.questions = _clean_list(self.questions)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> ReadingGuide:
        if not isinstance(data, dict):
            raise ValidationError("Reading guide data must be a dictionary.")
        return cls(
            book_key=data.get("book_key"),
            summary=data.get("summary"),
            reading_level=data.get("reading_level"),
            questions=data.get("questions"),
        )
