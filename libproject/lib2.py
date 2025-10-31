"""
Library Management System (Console-based, OOP, In-Memory)
Features:
- Roles: Student, Faculty, Admin(Librarian)
- Book CRUD (Admin)
- Search / View books
- Borrow / Return (Student/Faulty rules applied)
- Transaction logging with fine calculation (students only)
- Simple username/password auth (in-memory)
- Demonstrates OOP: classes, inheritance, encapsulation
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import uuid
import getpass
import sys
import json
import os
from typing import Dict, List, Optional


# ---------- Data Classes ----------

@dataclass
class Book:
    book_id: str
    title: str
    author: str
    isbn: str
    total_copies: int
    available_copies: int

    def __str__(self):
        return (f"[{self.book_id}] {self.title} - {self.author} | ISBN:{self.isbn} "
                f"| Available: {self.available_copies}/{self.total_copies}")


@dataclass
class Transaction:
    transaction_id: str
    user_id: str
    book_id: str
    borrow_date: datetime
    due_date: datetime
    return_date: Optional[datetime] = None
    fine_amount: float = 0.0
    status: str = "Borrowed"  # or "Returned"

    def __str__(self):
        borrow = self.borrow_date.strftime("%Y-%m-%d")
        due = self.due_date.strftime("%Y-%m-%d")
        ret = self.return_date.strftime("%Y-%m-%d") if self.return_date else "Not returned"
        return (f"Txn {self.transaction_id}: User({self.user_id}) Book({self.book_id}) "
                f"Borrowed: {borrow} Due: {due} Returned: {ret} Fine: {self.fine_amount:.2f} Status: {self.status}")


# ---------- User Classes ----------

class User:
    def __init__(self, user_id: str, name: str, email: str, username: str, password: str, role: str):
        self.user_id = user_id
        self.name = name
        self.email = email
        self.username = username
        self._password = password  # in-memory only
        self.role = role
        self.borrowed_books: List[str] = []

    def check_password(self, password: str) -> bool:
        return self._password == password

    def can_borrow_more(self) -> bool:
        # Default: unlimited (override in Student)
        return True

    def borrow_limit(self) -> Optional[int]:
        return None  # None means unlimited

    def is_exempt_from_fine(self) -> bool:
        # Faculty exempt, Student not
        return False

    def __str__(self):
        return f"{self.role} {self.name} ({self.user_id})"


class Student(User):
    MAX_BORROW = 3

    def __init__(self, user_id, name, email, username, password):
        super().__init__(user_id, name, email, username, password, role="Student")

    def can_borrow_more(self) -> bool:
        return len(self.borrowed_books) < Student.MAX_BORROW

    def borrow_limit(self) -> Optional[int]:
        return Student.MAX_BORROW

    def is_exempt_from_fine(self) -> bool:
        return False


class Faculty(User):
    def __init__(self, user_id, name, email, username, password):
        super().__init__(user_id, name, email, username, password, role="Faculty")

    def can_borrow_more(self) -> bool:
        return True  # unlimited

    def borrow_limit(self) -> Optional[int]:
        return None  # unlimited

    def is_exempt_from_fine(self) -> bool:
        return True


class Admin(User):
    def __init__(self, user_id, name, email, username, password):
        super().__init__(user_id, name, email, username, password, role="Admin")

    def can_borrow_more(self) -> bool:
        return True


# ---------- Library Manager ----------


class Library:
    DUE_DAYS = 14
    FINE_PER_DAY = 5.0  # currency units per day for students
    DATA_FILE = "library_data.json"

    def __init__(self):
        self.books: Dict[str, Book] = {}
        self.users: Dict[str, User] = {}
        self.transactions: Dict[str, Transaction] = {}
        self.username_index: Dict[str, str] = {}
        self._load_data()
        if not self.users:
            # Bootstrap admin user if no users exist
            self._create_default_admin()

    def _save_data(self):
        # Convert objects to JSON-serializable structures
        def book_to_dict(b):
            return {
                'book_id': b.book_id,
                'title': b.title,
                'author': b.author,
                'isbn': b.isbn,
                'total_copies': b.total_copies,
                'available_copies': b.available_copies,
            }

        def user_to_dict(u):
            return {
                'class': u.__class__.__name__,
                'user_id': u.user_id,
                'name': u.name,
                'email': u.email,
                'username': u.username,
                '_password': getattr(u, '_password', ''),
                'role': u.role,
                'borrowed_books': list(u.borrowed_books) if getattr(u, 'borrowed_books', None) else [],
            }

        def txn_to_dict(t):
            return {
                'transaction_id': t.transaction_id,
                'user_id': t.user_id,
                'book_id': t.book_id,
                'borrow_date': t.borrow_date.isoformat(),
                'due_date': t.due_date.isoformat(),
                'return_date': t.return_date.isoformat() if t.return_date else None,
                'fine_amount': t.fine_amount,
                'status': t.status,
            }

        data = {
            'books': {bid: book_to_dict(b) for bid, b in self.books.items()},
            'users': {uid: user_to_dict(u) for uid, u in self.users.items()},
            'transactions': {tid: txn_to_dict(t) for tid, t in self.transactions.items()},
            'username_index': self.username_index,
        }
        with open(self.DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    def _load_data(self):
        if not os.path.exists(self.DATA_FILE):
            self.books = {}
            self.users = {}
            self.transactions = {}
            self.username_index = {}
            return

        try:
            with open(self.DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # reconstruct books
            books = {}
            for bid, bd in data.get('books', {}).items():
                books[bid] = Book(bd['book_id'], bd['title'], bd['author'], bd['isbn'], bd['total_copies'], bd['available_copies'])

            # reconstruct users
            users = {}
            for uid, ud in data.get('users', {}).items():
                cls = ud.get('class', 'User')
                if cls == 'Student':
                    u = Student(ud['user_id'], ud['name'], ud['email'], ud['username'], ud.get('_password', ''))
                elif cls == 'Faculty':
                    u = Faculty(ud['user_id'], ud['name'], ud['email'], ud['username'], ud.get('_password', ''))
                elif cls == 'Admin':
                    u = Admin(ud['user_id'], ud['name'], ud['email'], ud['username'], ud.get('_password', ''))
                else:
                    # fallback generic User
                    u = User(ud['user_id'], ud['name'], ud['email'], ud['username'], ud.get('_password', ''), ud.get('role', ''))
                u.borrowed_books = list(ud.get('borrowed_books', []))
                users[uid] = u

            # reconstruct transactions
            transactions = {}
            for tid, td in data.get('transactions', {}).items():
                borrow_date = datetime.fromisoformat(td['borrow_date'])
                due_date = datetime.fromisoformat(td['due_date'])
                return_date = datetime.fromisoformat(td['return_date']) if td.get('return_date') else None
                txn = Transaction(td['transaction_id'], td['user_id'], td['book_id'], borrow_date, due_date)
                txn.return_date = return_date
                txn.fine_amount = td.get('fine_amount', 0.0)
                txn.status = td.get('status', 'Borrowed')
                transactions[tid] = txn

            self.books = books
            self.users = users
            self.transactions = transactions
            self.username_index = data.get('username_index', {})
        except Exception:
            # on any error, start fresh to avoid corrupt state
            self.books = {}
            self.users = {}
            self.transactions = {}
            self.username_index = {}

    # ---------- Utilities ----------
    @staticmethod
    def _generate_id(prefix: str = "") -> str:
        return prefix + str(uuid.uuid4())[:8]

    def _find_book_by_isbn(self, isbn: str) -> Optional[Book]:
        for b in self.books.values():
            if b.isbn == isbn:
                return b
        return None

    # ---------- User Management ----------
    def register_user(self, name: str, email: str, username: str, password: str, role: str) -> User:
        if username in self.username_index:
            raise ValueError("Username already exists.")
        user_id = self._generate_id("U-")
        if role.lower() == "student":
            user = Student(user_id, name, email, username, password)
        elif role.lower() == "faculty":
            user = Faculty(user_id, name, email, username, password)
        elif role.lower() == "admin":
            user = Admin(user_id, name, email, username, password)
        else:
            raise ValueError("Invalid role")
        self.users[user_id] = user
        self.username_index[username] = user_id
        self._save_data()
        return user

    def login(self, username: str, password: str) -> Optional[User]:
        uid = self.username_index.get(username)
        if not uid:
            return None
        user = self.users.get(uid)
        if user and user.check_password(password):
            return user
        return None

    def _create_default_admin(self):
        # default admin: username=admin, password=admin (encourage changing)
        try:
            admin = self.register_user("Librarian", "admin@library", "admin", "admin", "admin")
            print("Default admin created: username='admin' password='admin'")
            print("Please change admin credentials after first login.")
        except ValueError:
            pass

    # ---------- Book CRUD ----------
    def add_book(self, title: str, author: str, isbn: str, total_copies: int) -> Book:
        if self._find_book_by_isbn(isbn):
            raise ValueError("A book with same ISBN already exists.")
        book_id = self._generate_id("B-")
        book = Book(book_id, title, author, isbn, total_copies, total_copies)
        self.books[book_id] = book
        self._save_data()
        return book

    def view_books(self, search: str = "") -> List[Book]:
        if not search:
            return list(self.books.values())
        search_low = search.lower()
        results = []
        for b in self.books.values():
            if (search_low in b.title.lower() or
                    search_low in b.author.lower() or
                    search_low in b.isbn.lower()):
                results.append(b)
        return results

    def update_book(self, book_id: str, **kwargs) -> Book:
        book = self.books.get(book_id)
        if not book:
            raise KeyError("Book not found.")
        # allowed updates: title, author, isbn, total_copies
        if 'title' in kwargs:
            book.title = kwargs['title']
        if 'author' in kwargs:
            book.author = kwargs['author']
        if 'isbn' in kwargs:
            # check isbn uniqueness
            existing = self._find_book_by_isbn(kwargs['isbn'])
            if existing and existing.book_id != book_id:
                raise ValueError("Another book has this ISBN.")
            book.isbn = kwargs['isbn']
        if 'total_copies' in kwargs:
            new_total = int(kwargs['total_copies'])
            borrowed = book.total_copies - book.available_copies
            if new_total < borrowed:
                raise ValueError("Cannot set total copies less than currently borrowed copies.")
            # adjust available copies accordingly
            diff = new_total - book.total_copies
            book.total_copies = new_total
            book.available_copies += diff
            if book.available_copies < 0:
                book.available_copies = 0
        self._save_data()
        return book

    def delete_book(self, book_id: str) -> None:
        book = self.books.get(book_id)
        if not book:
            raise KeyError("Book not found.")
        borrowed = book.total_copies - book.available_copies
        if borrowed > 0:
            raise ValueError("Cannot delete book while copies are borrowed.")
        del self.books[book_id]
        self._save_data()

    # ---------- Borrow / Return ----------
    def borrow_book(self, user: User, book_id: str) -> Transaction:
        book = self.books.get(book_id)
        if not book:
            raise KeyError("Book not found.")
        if book.available_copies <= 0:
            raise ValueError("Book not available right now.")
        if not user.can_borrow_more():
            raise ValueError("User has reached their borrow limit.")

        # create transaction
        txn_id = self._generate_id("T-")
        borrow_date = datetime.now()
        due_date = borrow_date + timedelta(days=Library.DUE_DAYS)
        txn = Transaction(txn_id, user.user_id, book.book_id, borrow_date, due_date)
        self.transactions[txn_id] = txn

        # update book and user
        book.available_copies -= 1
        user.borrowed_books.append(book.book_id)
        self._save_data()
        return txn

    def return_book(self, user: User, book_id: str) -> Transaction:
        book = self.books.get(book_id)
        if not book:
            raise KeyError("Book not found.")

        # find active transaction for this user-book
        active_txn = None
        for txn in self.transactions.values():
            if (txn.user_id == user.user_id and txn.book_id == book_id and txn.status == "Borrowed"):
                active_txn = txn
                break
        if not active_txn:
            raise ValueError("No active borrow transaction found for this user and book.")

        # process return
        return_date = datetime.now()
        active_txn.return_date = return_date
        # calculate fine only if user is not exempt
        if not user.is_exempt_from_fine():
            days_late = (return_date.date() - active_txn.due_date.date()).days
            if days_late > 0:
                active_txn.fine_amount = days_late * Library.FINE_PER_DAY
            else:
                active_txn.fine_amount = 0.0
        else:
            active_txn.fine_amount = 0.0

        active_txn.status = "Returned"

        # update book and user
        book.available_copies += 1
        if book.book_id in user.borrowed_books:
            user.borrowed_books.remove(book.book_id)
        self._save_data()
        return active_txn

    # ---------- Transaction Access ----------
    def list_transactions_for_user(self, user: User) -> List[Transaction]:
        return [t for t in self.transactions.values() if t.user_id == user.user_id]

    def list_all_transactions(self) -> List[Transaction]:
        return list(self.transactions.values())

    # ---------- Reports (optional) ----------
    def report_most_borrowed_books(self, top_n: int = 5) -> List[tuple]:
        counter: Dict[str, int] = {}
        for t in self.transactions.values():
            counter[t.book_id] = counter.get(t.book_id, 0) + 1
        # sort by count
        sorted_items = sorted(counter.items(), key=lambda x: x[1], reverse=True)
        result = []
        for book_id, count in sorted_items[:top_n]:
            book = self.books.get(book_id)
            if book:
                result.append((book, count))
        return result

    def report_overdue_users(self) -> List[tuple]:
        overdue = []
        today = datetime.now().date()
        for t in self.transactions.values():
            if t.status == "Borrowed" and t.due_date.date() < today:
                user = self.users.get(t.user_id)
                days_late = (today - t.due_date.date()).days
                overdue.append((user, t, days_late))
        return overdue


# ---------- Console UI Helpers ----------

def input_hidden(prompt: str) -> str:
    # getpass may not work in some environments; fallback to input if necessary
    try:
        return getpass.getpass(prompt)
    except Exception:
        return input(prompt)


def prompt_new_user(library: Library) -> User:
    print("\n--- Register New User ---")
    name = input("Full name: ").strip()
    email = input("Email: ").strip()
    username = input("Username: ").strip()
    password = input_hidden("Password: ")
    role = ""
    while role.lower() not in ("student", "faculty"):
        role = input("Role (Student / Faculty / Admin): ").strip()
    user = library.register_user(name, email, username, password, role)
    print(f"Registered {user}")
    return user


def prompt_login(library: Library) -> Optional[User]:
    print("\n--- Login ---")
    username = input("Username: ").strip()
    password = input_hidden("Password: ")
    user = library.login(username, password)
    if not user:
        print("Invalid username/password.")
        return None
    print(f"Welcome, {user.name} ({user.role})")
    return user


def admin_menu(library: Library, admin: Admin):
    while True:
        print("\n--- Admin Menu ---")
        print("1. Add Book")
        print("2. Update Book")
        print("3. Delete Book")
        print("4. View All Books")
        print("5. View All Transactions")
        print("6. Reports")
        print("7. Logout")
        choice = input("Choice: ").strip()
        if choice == "1":
            try:
                title = input("Title: ").strip()
                author = input("Author: ").strip()
                isbn = input("ISBN: ").strip()
                total = int(input("Total copies: ").strip())
                book = library.add_book(title, author, isbn, total)
                print("Added:", book)
            except Exception as e:
                print("Error:", e)
        elif choice == "2":
            bid = input("Book ID to update: ").strip()
            try:
                updates = {}
                t = input("New title (leave blank to keep): ").strip()
                if t: updates['title'] = t
                a = input("New author (leave blank to keep): ").strip()
                if a: updates['author'] = a
                i = input("New ISBN (leave blank to keep): ").strip()
                if i: updates['isbn'] = i
                tot = input("New total copies (leave blank to keep): ").strip()
                if tot: updates['total_copies'] = int(tot)
                book = library.update_book(bid, **updates)
                print("Updated:", book)
            except Exception as e:
                print("Error:", e)
        elif choice == "3":
            bid = input("Book ID to delete: ").strip()
            try:
                library.delete_book(bid)
                print("Deleted book", bid)
            except Exception as e:
                print("Error:", e)
        elif choice == "4":
            print("\nBooks in library:")
            for b in library.view_books():
                print(b)
        elif choice == "5":
            print("\nAll Transactions:")
            for t in library.list_all_transactions():
                print(t)
        elif choice == "6":
            print("\nReports:")
            top = library.report_most_borrowed_books(5)
            if top:
                print("Most borrowed books:")
                for book, count in top:
                    print(f"{book.title} - borrowed {count} times")
            overdue = library.report_overdue_users()
            if overdue:
                print("\nOverdue entries:")
                for user, txn, days_late in overdue:
                    print(f"{user.name} has {txn.book_id} overdue by {days_late} days (Txn {txn.transaction_id})")
            else:
                print("No overdue entries.")
        elif choice == "7":
            break
        else:
            print("Invalid choice.")


def user_menu(library: Library, user: User):
    while True:
        print(f"\n--- {user.role} Menu ---")
        print("1. View Available Books")
        print("2. Search Books")
        print("3. Borrow Book")
        print("4. Return Book")
        print("5. View My Borrowed Books")
        print("6. View My Transactions")
        print("7. Logout")
        choice = input("Choice: ").strip()

        if choice == "1":
            print("\nAvailable Books:")
            for b in library.view_books():
                print(b)
        elif choice == "2":
            q = input("Search term (title/author/isbn): ").strip()
            res = library.view_books(q)
            if not res:
                print("No results.")
            else:
                for b in res:
                    print(b)
        elif choice == "3":
            # Borrow
            if not user.can_borrow_more():
                limit = user.borrow_limit()
                print(f"You have reached your borrow limit ({limit} books).")
                continue
            bid = input("Enter Book ID to borrow: ").strip()
            try:
                txn = library.borrow_book(user, bid)
                print("Borrow successful. Transaction:")
                print(txn)
                print(f"Due date: {txn.due_date.strftime('%Y-%m-%d')}")
            except Exception as e:
                print("Error:", e)
        elif choice == "4":
            bid = input("Enter Book ID to return: ").strip()
            try:
                txn = library.return_book(user, bid)
                print("Return processed:")
                print(txn)
                if txn.fine_amount > 0:
                    print(f"You owe a fine of: {txn.fine_amount:.2f}")
            except Exception as e:
                print("Error:", e)
        elif choice == "5":
            if not user.borrowed_books:
                print("No borrowed books.")
            else:
                print("Currently borrowed:")
                for b_id in user.borrowed_books:
                    book = library.books.get(b_id)
                    print(book if book else b_id)
        elif choice == "6":
            txns = library.list_transactions_for_user(user)
            if not txns:
                print("No transactions.")
            else:
                for t in txns:
                    print(t)
        elif choice == "7":
            break
        else:
            print("Invalid choice.")


# ---------- Main Program ----------

def main():
    library = Library()

    # For quick demo/testing, add some sample books
    try:
        library.add_book("Introduction to Algorithms", "Cormen et al.", "9780262033848", 3)
        library.add_book("Clean Code", "Robert C. Martin", "9780132350884", 2)
        library.add_book("Artificial Intelligence: A Modern Approach", "Russell & Norvig", "9780136042594", 1)
    except Exception:
        pass

    print("\nWelcome to the Library Management System (Console)")
    while True:
        print("\n1. Register (Student/Faculty)")
        print("2. Login")
        print("3. Exit")
        choice = input("Choice: ").strip()
        if choice == "1":
            try:
                user = prompt_new_user(library)
            except Exception as e:
                print("Registration error:", e)
        elif choice == "2":
            user = prompt_login(library)
            if not user:
                continue
            if isinstance(user, Admin):
                admin_menu(library, user)
            else:
                user_menu(library, user)
        elif choice == "3":
            print("Goodbye.")
            sys.exit(0)
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()