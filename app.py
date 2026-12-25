"""Book Tracker: three shelves for the books you own, are reading, or want."""
import argparse
import os
from urllib.parse import urlsplit

import requests
from flask import Flask, abort, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

# The stored values stay as they were in the first version, so old databases open.
SHELVES = {
    "In Progress": "Reading now",
    "Want to Read": "Up next",
    "Finished": "Finished",
}
GOOGLE_BOOKS = "https://www.googleapis.com/books/v1/volumes"

DEMO_BOOKS = [
    ("Middlemarch", "George Eliot", "In Progress"),
    ("The Time Machine", "H. G. Wells", "In Progress"),
    ("Moby-Dick", "Herman Melville", "Want to Read"),
    ("The Moonstone", "Wilkie Collins", "Want to Read"),
    ("Walden", "Henry David Thoreau", "Want to Read"),
    ("Dracula", "Bram Stoker", "Finished"),
    ("Persuasion", "Jane Austen", "Finished"),
    ("Frankenstein", "Mary Shelley", "Finished"),
    ("Treasure Island", "Robert Louis Stevenson", "Finished"),
    ("The Awakening", "Kate Chopin", "Finished"),
]

db = SQLAlchemy()


class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    image_url = db.Column(db.String(300))

    @property
    def cloth(self):
        """Pick one of six cover colours. The same title always gets the same one."""
        return sum(place * ord(letter) for place, letter in enumerate(self.title, 1)) % 6


def find_cover(title, author):
    """Return a cover address from Google Books, or None. Never blocks adding a book."""
    try:
        reply = requests.get(
            GOOGLE_BOOKS,
            params={"q": f"intitle:{title} inauthor:{author}", "maxResults": 5},
            timeout=4,
        )
        reply.raise_for_status()
        for item in reply.json().get("items", []):
            link = item.get("volumeInfo", {}).get("imageLinks", {}).get("thumbnail")
            if link and len(link) <= 300:
                return link.replace("http://", "https://", 1)
    except (requests.RequestException, ValueError):
        pass
    return None


def create_app(database="sqlite:///books.db", demo=False):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:" if demo else database
    app.secret_key = os.urandom(24)  # only signs the short "book added" messages
    db.init_app(app)

    with app.app_context():
        db.create_all()
        if demo:
            db.session.add_all(Book(title=t, author=a, status=s) for t, a, s in DEMO_BOOKS)
            db.session.commit()

    @app.before_request
    def same_site_only():
        """Refuse changes sent by a form on some other website."""
        origin = request.headers.get("Origin")
        if request.method == "POST" and origin and urlsplit(origin).netloc != request.host:
            abort(403)

    @app.get("/")
    def home():
        books = Book.query.order_by(Book.title).all()
        shelves = [(key, name, [b for b in books if b.status == key]) for key, name in SHELVES.items()]
        return render_template("index.html", shelves=shelves, choices=SHELVES, total=len(books))

    @app.post("/add")
    def add_book():
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        status = request.form.get("status")
        if not title or not author or status not in SHELVES:
            abort(400, "A book needs a title, an author and a shelf.")
        if len(title) > 100 or len(author) > 100:
            abort(400, "Titles and authors can be up to 100 characters.")
        cover = None if demo else find_cover(title, author)
        db.session.add(Book(title=title, author=author, status=status, image_url=cover))
        db.session.commit()
        flash(f"Added {title}")
        return redirect(url_for("home"))

    @app.post("/move/<int:book_id>")
    def move_book(book_id):
        book = db.get_or_404(Book, book_id)
        status = request.form.get("status")
        if status not in SHELVES:
            abort(400, "That shelf does not exist.")
        book.status = status
        db.session.commit()
        flash(f"Moved {book.title} to {SHELVES[status]}")
        return redirect(url_for("home"))

    @app.post("/delete/<int:book_id>")
    def delete_book(book_id):
        book = db.get_or_404(Book, book_id)
        db.session.delete(book)
        db.session.commit()
        flash(f"Removed {book.title}")
        return redirect(url_for("home"))

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="start with sample books, saved nowhere")
    parser.add_argument("--port", type=int, default=5000)
    options = parser.parse_args()
    create_app(demo=options.demo).run(port=options.port)
