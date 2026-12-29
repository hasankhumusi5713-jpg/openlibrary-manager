from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
DB_PATH = Path(__file__).with_name("library.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            isbn TEXT DEFAULT '',
            total_copies INTEGER NOT NULL DEFAULT 1,
            available_copies INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT DEFAULT '',
            member_code TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS loans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER NOT NULL REFERENCES books(id),
            member_id INTEGER NOT NULL REFERENCES members(id),
            issued_on TEXT NOT NULL DEFAULT (date('now')),
            returned_on TEXT
        );
        """)

@app.route("/")
def index():
    with db() as conn:
        stats = {
            "books": conn.execute("SELECT COUNT(*) FROM books").fetchone()[0],
            "members": conn.execute("SELECT COUNT(*) FROM members").fetchone()[0],
            "active": conn.execute("SELECT COUNT(*) FROM loans WHERE returned_on IS NULL").fetchone()[0],
            "available": conn.execute("SELECT COALESCE(SUM(available_copies),0) FROM books").fetchone()[0],
        }
        loans = conn.execute("""
            SELECT loans.id, books.title, members.name, loans.issued_on
            FROM loans JOIN books ON books.id=loans.book_id
            JOIN members ON members.id=loans.member_id
            WHERE loans.returned_on IS NULL ORDER BY loans.issued_on DESC
        """).fetchall()
    return render_template("index.html", stats=stats, loans=loans)

@app.route("/books", methods=["GET", "POST"])
def books():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        isbn = request.form.get("isbn", "").strip()
        try:
            copies = max(1, int(request.form.get("copies", "1")))
        except ValueError:
            copies = 1
        if not title or not author:
            flash("Book title and author are required.", "error")
        else:
            with db() as conn:
                conn.execute("INSERT INTO books(title,author,isbn,total_copies,available_copies) VALUES(?,?,?,?,?)",
                             (title, author, isbn, copies, copies))
            flash("Book added.", "success")
        return redirect(url_for("books"))
    q = request.args.get("q", "").strip()
    with db() as conn:
        rows = conn.execute("""SELECT * FROM books
            WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ? ORDER BY title""",
            (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    return render_template("books.html", books=rows, q=q)

@app.route("/members", methods=["GET", "POST"])
def members():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        code = request.form.get("member_code", "").strip()
        if not name:
            flash("Member name is required.", "error")
        else:
            with db() as conn:
                conn.execute("INSERT INTO members(name,email,member_code) VALUES(?,?,?)", (name,email,code))
            flash("Member added.", "success")
        return redirect(url_for("members"))
    q = request.args.get("q", "").strip()
    with db() as conn:
        rows = conn.execute("""SELECT * FROM members
            WHERE name LIKE ? OR email LIKE ? OR member_code LIKE ? ORDER BY name""",
            (f"%{q}%", f"%{q}%", f"%{q}%")).fetchall()
    return render_template("members.html", members=rows, q=q)

@app.route("/issue", methods=["GET", "POST"])
def issue():
    with db() as conn:
        if request.method == "POST":
            book_id = request.form.get("book_id", type=int)
            member_id = request.form.get("member_id", type=int)
            book = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
            member = conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
            if not book or not member:
                flash("Choose a valid book and member.", "error")
            elif book["available_copies"] < 1:
                flash("No copies of that book are currently available.", "error")
            else:
                conn.execute("INSERT INTO loans(book_id,member_id) VALUES(?,?)", (book_id, member_id))
                conn.execute("UPDATE books SET available_copies=available_copies-1 WHERE id=?", (book_id,))
                flash("Book issued successfully.", "success")
            return redirect(url_for("index"))
        books = conn.execute("SELECT * FROM books WHERE available_copies > 0 ORDER BY title").fetchall()
        members = conn.execute("SELECT * FROM members ORDER BY name").fetchall()
    return render_template("issue.html", books=books, members=members)

@app.post("/return/<int:loan_id>")
def return_book(loan_id):
    with db() as conn:
        loan = conn.execute("SELECT * FROM loans WHERE id=? AND returned_on IS NULL", (loan_id,)).fetchone()
        if loan:
            conn.execute("UPDATE loans SET returned_on=date('now') WHERE id=?", (loan_id,))
            conn.execute("UPDATE books SET available_copies=available_copies+1 WHERE id=?", (loan["book_id"],))
            flash("Book marked as returned.", "success")
        else:
            flash("That loan is already returned or does not exist.", "error")
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
