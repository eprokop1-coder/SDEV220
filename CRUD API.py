"""
Book CRUD API


Run it:
    pip install flask flask-sqlalchemy
    flask --app application run
"""

from flask import Flask, request
from flask_sqlalchemy import SQLAlchemy

# Create the Flask app and point SQLAlchemy at a local SQLite file.
# SQLite needs no server, so data.db is created next to this script.
app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///data.db"
db = SQLAlchemy(app)


# ---------------------------------------------------------------------
# Model: one class = one table, one class attribute = one column
# ---------------------------------------------------------------------
class Book(db.Model):
    # Primary key. SQLAlchemy auto-increments it, so clients never send it.
    id = db.Column(db.Integer, primary_key=True)

    # unique=True stops duplicate titles; nullable=False makes it required.
    book_name = db.Column(db.String(120), unique=True, nullable=False)

    # Author and publisher are required too. They are not unique because
    # one author or publisher can have many books.
    author = db.Column(db.String(80), nullable=False)
    publisher = db.Column(db.String(80), nullable=False)

    # Controls how a Book prints in the console, e.g. Book('Dune', ...)
    def __repr__(self):
        return f"{self.book_name} - {self.author} - {self.publisher}"

    # Turns a Book object into a plain dict. Flask converts dicts to JSON
    # automatically, which is why every route below returns dicts.
    def to_dict(self):
        return {
            "id": self.id,
            "book_name": self.book_name,
            "author": self.author,
            "publisher": self.publisher,
        }


# Build the table if it does not exist yet. Flask-SQLAlchemy 3.x needs an
# app context for this; in the video it was done by hand in a Python shell.
with app.app_context():
    db.create_all()


# ---------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------
@app.route("/")
def index():
    return "Hello! The Book API is running."


# READ (all)
@app.route("/books", methods=["GET"])
def get_books():
    books = Book.query.all()
    return {"books": [book.to_dict() for book in books]}


# READ (one)
@app.route("/books/<int:id>", methods=["GET"])
def get_book(id):
    # get_or_404 sends a 404 automatically if the id is not in the table,
    # instead of crashing on None.
    book = Book.query.get_or_404(id)
    return book.to_dict()


# CREATE
@app.route("/books", methods=["POST"])
def add_book():
    data = request.get_json(silent=True) or {}

    # Check required fields before touching the database so the client
    # gets a clear 400 instead of a raw database error.
    missing = [f for f in ("book_name", "author", "publisher") if not data.get(f)]
    if missing:
        return {"error": f"Missing field(s): {', '.join(missing)}"}, 400

    if Book.query.filter_by(book_name=data["book_name"]).first():
        return {"error": "A book with that name already exists"}, 409

    book = Book(
        book_name=data["book_name"],
        author=data["author"],
        publisher=data["publisher"],
    )
    db.session.add(book)    # stage the new row
    db.session.commit()     # write it to data.db
    return book.to_dict(), 201   # 201 = Created


# UPDATE
@app.route("/books/<int:id>", methods=["PUT"])
def update_book(id):
    book = Book.query.get_or_404(id)
    data = request.get_json(silent=True) or {}

    # Only change the fields that were sent, so a client can update
    # just the publisher without resending everything.
    if "book_name" in data:
        clash = Book.query.filter_by(book_name=data["book_name"]).first()
        if clash and clash.id != book.id:
            return {"error": "A book with that name already exists"}, 409
        book.book_name = data["book_name"]
    if "author" in data:
        book.author = data["author"]
    if "publisher" in data:
        book.publisher = data["publisher"]

    # The object is already tracked by the session, so commit is enough.
    db.session.commit()
    return book.to_dict()


# DELETE
@app.route("/books/<int:id>", methods=["DELETE"])
def delete_book(id):
    book = Book.query.get_or_404(id)
    db.session.delete(book)
    db.session.commit()
    return {"message": f"Book {id} deleted"}


if __name__ == "__main__":
    app.run(debug=True)
