import requests
from dataclasses import dataclass
from typing import List, Optional

class BookNotFoundError(Exception):
    pass

class BookAPIError(Exception):
    pass

@dataclass
class Book:
    title: str
    authors: List[str]
    isbn: Optional[str] = None
    year: Optional[int] = None
    cover_url: Optional[str] = None
    subjects: List[str] = None
    def __post_init__(self):
        if self.subjects is None:
            self.subjects = []

class OpenLibraryClient:
    BASE_URL = "https://openlibrary.org"
    def __init__(self, timeout=10):
        self.timeout = timeout
        self.session = requests.Session()

    def _parse_doc(self, doc) -> Book:
        title = doc.get("title", "Unknown Title")
        authors = doc.get("author_name", [])
        isbn_list = doc.get("isbn", [])
        isbn = isbn_list[0] if isbn_list else None
        year = doc.get("first_publish_year")
        cover_id = doc.get("cover_i")
        cover_url = f"https://covers.openlibrary.org/b/id/{cover_id}-M.jpg" if cover_id else None
        subjects = doc.get("subject", [])[:5] if doc.get("subject") else []
        return Book(title=title, authors=authors, isbn=isbn, year=year, cover_url=cover_url, subjects=subjects)

    def _search(self, params) -> List[Book]:
        try:
            resp = self.session.get(f"{self.BASE_URL}/search.json", params=params, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            raise BookAPIError(f"API/network error: {e}")
        docs = data.get("docs", [])
        if not docs:
            raise BookNotFoundError("No books found")
        return [self._parse_doc(d) for d in docs[:10]]

    def search_by_title(self, title: str) -> List[Book]:
        if not title or not title.strip():
            raise ValueError("Search title cannot be empty")
        return self._search({"title": title.strip()})

    def search_by_author(self, author: str) -> List[Book]:
        if not author or not author.strip():
            raise ValueError("Search author cannot be empty")
        return self._search({"author": author.strip()})

    def search_by_isbn(self, isbn: str) -> Book:
        if not isbn or not isbn.strip():
            raise ValueError("ISBN cannot be empty")
        clean = isbn.replace("-", "").replace(" ", "").strip()
        if not clean.isdigit() or len(clean) not in (10, 13):
            raise ValueError(f"Invalid ISBN: {isbn}")
        try:
            resp = self.session.get(f"{self.BASE_URL}/isbn/{clean}.json", timeout=self.timeout)
            if resp.status_code == 404:
                raise BookNotFoundError(f"No book found for ISBN {isbn}")
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as e:
            raise BookAPIError(f"API/network error: {e}")
        title = data.get("title", "Unknown Title")
        authors = [a.get("key", "Unknown") for a in data.get("authors", [])]
        year = None
        if data.get("publish_date"):
            try:
                year = int(data["publish_date"][-4:])
            except:
                year = None
        covers = data.get("covers", [])
        cover_url = f"https://covers.openlibrary.org/b/id/{covers[0]}-M.jpg" if covers else None
        return Book(title=title, authors=authors, isbn=clean, year=year, cover_url=cover_url)

    def suggest_similar_books(self, book: Book) -> List[Book]:
        if book.subjects:
            return self._search({"subject": book.subjects[0]})
        if book.authors:
            return self._search({"author": book.authors[0]})
        return []
