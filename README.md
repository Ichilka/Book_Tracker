# Book Tracker

Three shelves for the books you are reading, want to read, and have finished. It runs on your own computer and keeps your list in one small file.

![Three wooden shelves of books: Reading now, Up next and Finished](docs/shelves.png)

*Screenshot shows the sample books from `--demo`.*

## What it does

- Add a book with a title, author and shelf
- Move a book to another shelf as you read it
- Look up a cover on Google Books, or draw a cloth cover when there isn't one
- Remove a book, after asking first

## Run it

You need [Python 3.10 or newer](https://www.python.org/downloads/).

```bash
git clone https://github.com/Ichilka/Book_Tracker.git
cd Book_Tracker
pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000>.

To look around first with sample books that are saved nowhere:

```bash
python app.py --demo
```

![The Add a book window](docs/add.png)

## Good to know

- Your books are saved in `instance/books.db`. Copy that file to back them up.
- Adding a book sends its title and author to Google Books to find the cover. Nothing else leaves your computer.
- There is no sign-in, so it only listens on your own machine. Don't put it on the open internet.

## Tests

```bash
pip install pytest
python -m pytest
```

Built with Flask, SQLAlchemy and SQLite.
