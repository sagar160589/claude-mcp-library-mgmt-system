import os
import json
from datetime import datetime, timedelta
import pyodbc
from jinja2 import Template
from mcp.server import MCPServer

mcp = MCPServer("mcp-library-mgmt")

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATALOG_HTML_PATH = os.path.join(_BASE_DIR, "book_catalog_mcp.html")
CATALOG_TEMPLATE_PATH = os.path.join(_BASE_DIR, "book_catalog_template.html")


def render_catalog(**context) -> str:
    with open(CATALOG_TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template_source = f.read()
    return Template(template_source).render(**context)


def get_connection():
    server = os.environ["DB_SERVER"]
    database = os.environ["DB_NAME"]
    user = os.environ.get("DB_USER")
    password = os.environ.get("DB_PASSWORD")
    

    if user and password:
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={server};DATABASE={database};"
            f"UID={user};PWD={password}"
        )
    else:
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={server};DATABASE={database};"
            f"Trusted_Connection=yes"
        )
    return pyodbc.connect(conn_str)


@mcp.tool()
def list_books(category: str = None) -> str:
    """List books in the library, optionally filtered by category name.

    Args:
        category: optional category name to filter by, e.g. 'Fantasy'
    """
    query = (
        "SELECT b.BookID, b.Title, b.Author, b.ISBN, c.CategoryName, "
        "b.TotalCopies, b.AvailableCopies,b.Price "
        "FROM Books b JOIN Categories c ON b.CategoryID = c.CategoryID"
    )
    params = []
    if category:
        query += " WHERE c.CategoryName = ?"
        params.append(category)
    query += " ORDER BY b.Title"

    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        columns = [col[0] for col in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        conn.close()

    books = [
        {
            "title": r["Title"],
            "author": r["Author"],
            "category": r["CategoryName"],
            "isbn": r["ISBN"],
            "price": float(r["Price"]) if r["Price"] is not None else 0.0,
            "copies_available": r["AvailableCopies"],
        }
        for r in rows
    ]
    html = render_catalog(
        books=books,
        total_books=len(books),
        total_copies=sum(r["TotalCopies"] or 0 for r in rows),
        available_copies=sum(r["AvailableCopies"] or 0 for r in rows),
    )
    with open(CATALOG_HTML_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    if not rows:
        return f"No books found. {CATALOG_HTML_PATH} updated with an empty catalog."
    return f"{len(rows)} book(s) found. Catalog page updated at {CATALOG_HTML_PATH}."


@mcp.tool()
def list_members(search: str = None) -> str:
    """List library members, optionally filtered by name or email substring.

    Args:
        search: optional substring to match against FullName or Email
    """
    query = "SELECT MemberID, FullName, Email, Phone, JoinedAt FROM Members"
    params = []
    if search:
        query += " WHERE FullName LIKE ? OR Email LIKE ?"
        like = f"%{search}%"
        params.extend([like, like])
    query += " ORDER BY FullName"

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        columns = [col[0] for col in cursor.description]
        rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        conn.close()

    if not rows:
        return "No members found."
    return json.dumps(rows, default=str)


@mcp.tool()
def get_member_checkouts(member_name: str) -> str:
    """Get a member's checkout status by name: how many books are currently checked out
    (status = 'CheckedOut') vs. total ever, plus the list of books currently held with
    their due dates (and whether each is overdue).

    Args:
        member_name: the member's full name to look up
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT MemberID, FullName, Email FROM Members WHERE FullName = ?", member_name
        )
        members = cursor.fetchall()
        if not members:
            return f"No member found with name '{member_name}'."

        results = []
        for member_id, full_name, email in members:
            cursor.execute(
                "SELECT "
                "SUM(CASE WHEN Status = 'CheckedOut' THEN 1 ELSE 0 END), "
                "COUNT(*) "
                "FROM Checkouts WHERE MemberID = ?",
                member_id,
            )
            active, total = cursor.fetchone()

            cursor.execute(
                "SELECT CheckoutID, BookName, CheckoutDate, DueDate "
                "FROM Checkouts WHERE MemberID = ? AND Status = 'CheckedOut' "
                "ORDER BY DueDate",
                member_id,
            )
            columns = [col[0] for col in cursor.description]
            now = datetime.now()
            currently_holding = []
            for row in cursor.fetchall():
                book = dict(zip(columns, row))
                book["Overdue"] = book["DueDate"] is not None and book["DueDate"] < now
                currently_holding.append(book)

            results.append({
                "MemberID": member_id,
                "FullName": full_name,
                "Email": email,
                "ActiveCheckouts": active or 0,
                "TotalCheckouts": total or 0,
                "CurrentlyHolding": currently_holding,
            })
    finally:
        conn.close()

    return json.dumps(results, default=str)


@mcp.tool()
def add_book(title: str, author: str, isbn: str, category: str, total_copies: int = 1,available_copies: int = 1,price: float = 1.0) -> str:
    """Add a new book to the library.

    Args:
        title: book title
        author: book author
        isbn: unique ISBN
        category: existing category name, e.g. 'Fantasy'
        total_copies: number of copies to add, default 1
        price: price of the book,default 0.0
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT CategoryID FROM Categories WHERE CategoryName = ?", category)
        row = cursor.fetchone()
        if not row:
            return f"Error: category '{category}' does not exist."
        category_id = row[0]

        cursor.execute(
            "INSERT INTO Books (Title, Author, ISBN, CategoryID, TotalCopies, AvailableCopies,Price) "
            "OUTPUT INSERTED.BookID VALUES (?, ?, ?, ?, ?, ?,?)",
            title, author, isbn, category_id, total_copies, available_copies, price,
        )
        book_id = cursor.fetchone()[0]
        conn.commit()
        return f"Book added with BookID {book_id}."
    except pyodbc.IntegrityError as e:
        conn.rollback()
        return f"Error: could not add book (possibly duplicate ISBN): {e}"
    finally:
        conn.close()


@mcp.tool()
def delete_book(book_id: int) -> str:
    """Delete a single book from the library by its BookID.

    Args:
        book_id: the BookID to delete
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Books WHERE BookID = ?", book_id)
        if cursor.rowcount == 0:
            conn.rollback()
            return f"No book found with BookID {book_id}."
        conn.commit()
        return f"Book {book_id} deleted."
    except pyodbc.IntegrityError as e:
        conn.rollback()
        return f"Error: cannot delete book {book_id}, it has checkout history: {e}"
    finally:
        conn.close()


@mcp.tool()
def add_member(full_name: str, email: str, phone: str = None) -> str:
    """Add a new library member.

    Args:
        full_name: member's full name
        email: unique email address
        phone: optional phone number
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO Members (FullName, Email, Phone) OUTPUT INSERTED.MemberID VALUES (?, ?, ?)",
            full_name, email, phone,
        )
        member_id = cursor.fetchone()[0]
        conn.commit()
        return f"Member added with MemberID {member_id}."
    except pyodbc.IntegrityError as e:
        conn.rollback()
        return f"Error: could not add member (possibly duplicate email): {e}"
    finally:
        conn.close()


@mcp.tool()
def delete_member(member_id: int) -> str:
    """Delete a single member by their MemberID.

    Args:
        member_id: the MemberID to delete
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Members WHERE MemberID = ?", member_id)
        if cursor.rowcount == 0:
            conn.rollback()
            return f"No member found with MemberID {member_id}."
        conn.commit()
        return f"Member {member_id} deleted."
    except pyodbc.IntegrityError as e:
        conn.rollback()
        return f"Error: cannot delete member {member_id}, it has checkout history: {e}"
    finally:
        conn.close()


@mcp.tool()
def edit_member(member_id: int, full_name: str = None, email: str = None, phone: str = None) -> str:
    """Update one or more fields of an existing member. Only the fields you pass are changed.

    Args:
        member_id: the MemberID to update
        full_name: new full name, optional
        email: new email address, optional
        phone: new phone number, optional
    """
    updates = []
    params = []
    if full_name is not None:
        updates.append("FullName = ?")
        params.append(full_name)
    if email is not None:
        updates.append("Email = ?")
        params.append(email)
    if phone is not None:
        updates.append("Phone = ?")
        params.append(phone)
    if not updates:
        return "No fields provided to update."

    params.append(member_id)
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(f"UPDATE Members SET {', '.join(updates)} WHERE MemberID = ?", params)
        if cursor.rowcount == 0:
            conn.rollback()
            return f"No member found with MemberID {member_id}."
        conn.commit()
        return f"Member {member_id} updated."
    except pyodbc.IntegrityError as e:
        conn.rollback()
        return f"Error: could not update member (possibly duplicate email): {e}"
    finally:
        conn.close()


@mcp.tool()
def checkout_book(book_id: int, member_id: int, due_in_days: int = 14) -> str:
    """Check out a book to a member: creates a Checkouts entry and decrements available stock.

    Args:
        book_id: the BookID being checked out
        member_id: the MemberID checking it out
        due_in_days: number of days until due, default 28
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT Title, AvailableCopies FROM Books WHERE BookID = ?", book_id)
        book_row = cursor.fetchone()
        if not book_row:
            return f"No book found with BookID {book_id}."
        book_title, available_copies = book_row
        if available_copies <= 0:
            return "Book not available: no copies currently in stock."

        cursor.execute("SELECT FullName FROM Members WHERE MemberID = ?", member_id)
        member_row = cursor.fetchone()
        if not member_row:
            return f"No member found with MemberID {member_id}."
        member_name = member_row[0]

        due_date = datetime.now() + timedelta(days=due_in_days)
        cursor.execute(
            "UPDATE Books SET AvailableCopies = AvailableCopies - 1 WHERE BookID = ?", book_id
        )
        cursor.execute(
            "INSERT INTO Checkouts (BookID, MemberID, BookName, MemberName, DueDate, Status) "
            "OUTPUT INSERTED.CheckoutID VALUES (?, ?, ?, ?, ?, 'CheckedOut')",
            book_id, member_id, book_title, member_name, due_date,
        )
        checkout_id = cursor.fetchone()[0]
        conn.commit()
        return (
            f"'{book_title}' checked out to {member_name}. "
            f"CheckoutID {checkout_id}, due {due_date:%Y-%m-%d}."
        )
    except pyodbc.Error as e:
        conn.rollback()
        return f"Error during checkout: {e}"
    finally:
        conn.close()


@mcp.tool()
def return_book(checkout_id: int, damaged: bool = False) -> str:
    """Return a checked-out book: marks the Checkouts entry Returned and restores available stock.
    If the admin has confirmed the book came back damaged, pass damaged=True to charge a fine
    (90% of the book's price) and record a strike against the member; 3 strikes bans the member.

    Args:
        checkout_id: the CheckoutID being returned
        damaged: whether the admin confirmed the book was returned damaged, default False
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT BookID, MemberID, BookName, MemberName, Status FROM Checkouts WHERE CheckoutID = ?",
            checkout_id,
        )
        row = cursor.fetchone()
        if not row:
            return f"No checkout found with CheckoutID {checkout_id}."
        book_id, member_id, book_name, member_name, status = row
        if status == "Returned":
            return f"CheckoutID {checkout_id} was already returned."

        cursor.execute(
            "UPDATE Checkouts SET ReturnDate = ?, Status = 'Returned' WHERE CheckoutID = ?",
            datetime.now(), checkout_id,
        )
        cursor.execute(
            "UPDATE Books SET AvailableCopies = AvailableCopies + 1 WHERE BookID = ?", book_id
        )

        if not damaged:
            conn.commit()
            return f"'{book_name}' returned by {member_name} in good condition. CheckoutID {checkout_id}."

        cursor.execute("SELECT Price FROM Books WHERE BookID = ?", book_id)
        price_row = cursor.fetchone()
        price = float(price_row[0]) if price_row and price_row[0] is not None else 0.0
        fine = round(price * 0.90, 2)

        cursor.execute("SELECT BannedCount FROM Members WHERE MemberID = ?", member_id)
        current_strikes = cursor.fetchone()[0] or 0
        new_strikes = current_strikes + 1

        cursor.execute(
            "UPDATE Members SET BannedCount = ? WHERE MemberID = ?",
            new_strikes, member_id,
        )
        conn.commit()

        return (
            f"'{book_name}' returned by {member_name} DAMAGED. CheckoutID {checkout_id}. "
            f"Fine charged: {fine} (90% of price {price}). Strike {new_strikes}."
        )
    except pyodbc.Error as e:
        conn.rollback()
        return f"Error during return: {e}"
    finally:
        conn.close()


@mcp.tool()
def purge_returned_checkouts(confirm: bool = False) -> str:
    """Delete Checkouts rows with Status = 'Returned' only — never rows still checked out.
    Call with confirm=False first (the default) to preview the exact query and how many rows
    it would remove, without deleting anything. Only call again with confirm=True after the
    admin has seen that query and explicitly agreed to proceed.

    Args:
        confirm: set True only after the admin has seen the DELETE query and confirmed it
    """
    query = "DELETE FROM Checkouts WHERE Status = 'Returned'"
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM Checkouts WHERE Status = 'Returned'")
        count = cursor.fetchone()[0]

        if not confirm:
            return (
                f"Preview only, nothing deleted. Query: {query} "
                f"-> would delete {count} row(s) with Status = 'Returned'. "
                f"Call again with confirm=True to actually delete."
            )

        cursor.execute(query)
        deleted = cursor.rowcount
        conn.commit()
        return f"Purged {deleted} returned checkout row(s). Query: {query}"
    except pyodbc.Error as e:
        conn.rollback()
        return f"Error during purge: {e}"
    finally:
        conn.close()


if __name__ == "__main__":
    mcp.run()
