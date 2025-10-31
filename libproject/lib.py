from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import re

def validate_email(email):
    """Validate email format to ensure it ends with @gmail.com"""
    pattern = r'^[a-zA-Z0-9._%+-]+@gmail\.com$'
    if not re.match(pattern, email):
        raise ValueError("Invalid email format. Email must end with @gmail.com")
    return email

def validate_name(value):
    """Validate name format: Only letters and spaces, first letter of each word capitalized"""
    if not isinstance(value, str):
        raise ValueError("Name must be a string")
    if not value.strip():
        raise ValueError("Name cannot be empty")
    if not re.match(r'^[A-Za-z\s]+$', value):
        raise ValueError("Name can only contain letters and spaces")
    # Capitalize first letter of each word
    return ' '.join(word.capitalize() for word in value.strip().split())

def validate_roll_number(value):
    """Validate roll number format: 2 letters followed by 3 digits (e.g., CS001)"""
    if not re.match(r'^[A-Z]{2}\d{3}$', value.upper()):
        raise ValueError("Roll number must be 2 letters followed by 3 digits (e.g., CS001)")
    return value.upper()

def validate_integer(value, field_name):
    """Validate that the input is a positive integer"""
    try:
        num = int(value)
        if num <= 0:
            raise ValueError
        return num
    except ValueError:
        raise ValueError(f"{field_name} must be a positive integer")

# Book Class
class Book:
    def __init__(self, book_id, title, author, isbn, total_copies):
        self.book_id = validate_integer(book_id, "Book ID")
        self.title = validate_name(title)
        self.author = validate_name(author)
        self.isbn = str(isbn)
        self.total_copies = validate_integer(total_copies, "Total copies")
        self.available_copies = self.total_copies

    def __str__(self):
        return f"Book ID: {self.book_id}, Title: {self.title}, Author: {self.author}, ISBN: {self.isbn}, Available: {self.available_copies}/{self.total_copies}"

# User Classes
class User(ABC):
    def __init__(self, user_id, name, roll_number, email, role):
        self.user_id = validate_integer(user_id, "User ID")
        self.name = validate_name(name)
        self.roll_number = validate_roll_number(roll_number)
        self.email = validate_email(email)
        self.role = role
        self.borrowed_books = []

    @abstractmethod
    def can_borrow(self):
        pass

    @abstractmethod
    def calculate_fine(self, days_overdue):
        pass

class Student(User):
    MAX_BOOKS = 3
    FINE_PER_DAY = 5
    BORROW_DAYS = 14

    def __init__(self, user_id, name, roll_number, email):
        super().__init__(user_id, name, roll_number, email, "student")

    def can_borrow(self):
        return len(self.borrowed_books) < self.MAX_BOOKS

    def calculate_fine(self, days_overdue):
        return max(0, days_overdue * self.FINE_PER_DAY)

class Faculty(User):
    BORROW_DAYS = 30

    def __init__(self, user_id, name, roll_number, email):
        super().__init__(user_id, name, roll_number, email, "faculty")

    def can_borrow(self):
        return True

    def calculate_fine(self, days_overdue):
        return 0  # No fines for faculty




# Transaction Class
class Transaction:
    def __init__(self, transaction_id, user_id, book_id, borrow_date):
        self.transaction_id = validate_integer(transaction_id, "Transaction ID")
        self.user_id = validate_integer(user_id, "User ID")
        self.book_id = validate_integer(book_id, "Book ID")
        self.borrow_date = borrow_date
        self.due_date = None
        self.return_date = None
        self.fine_amount = 0
        self.status = "borrowed"

    def complete_return(self, return_date, fine_amount=0):
        self.return_date = return_date
        self.fine_amount = fine_amount
        self.status = "returned"

    def set_due_date(self, days):
        self.due_date = self.borrow_date + timedelta(days=days)

    def __str__(self):
        status_str = f"Status: {self.status.upper()}"
        if self.status == "borrowed":
            due = self.due_date.strftime('%Y-%m-%d') if self.due_date else 'N/A'
            return f"{status_str}, Due: {due}"
        returned = self.return_date.strftime('%Y-%m-%d') if self.return_date else 'N/A'
        return f"{status_str}, Returned: {returned}, Fine: Rs.{self.fine_amount}"

# Library Class
class Library:
    def __init__(self):
        self.books = {}
        self.users = {}
        self.transactions = []
        self._last_transaction_id = 0
        


    def add_book(self, title, author, isbn, total_copies):
        book_id = len(self.books) + 1
        try:
            book = Book(book_id, title, author, isbn, total_copies)
            self.books[book_id] = book
            return book_id
        except ValueError as e:
            raise ValueError(f"Error adding book: {str(e)}")

    def view_books(self):
        if not self.books:
            print("\nNo books in the library.")
            return
        print("\nLibrary Books:")
        for book in self.books.values():
            print(book)

    def update_book(self, book_id, title=None, author=None, isbn=None, total_copies=None):
        try:
            book_id = validate_integer(book_id, "Book ID")
            if book_id not in self.books:
                raise ValueError("Book not found")
            
            book = self.books[book_id]
            if title:
                book.title = validate_name(title)
            if author:
                book.author = validate_name(author)
            if isbn:
                book.isbn = str(isbn)
            if total_copies is not None:
                total_copies = validate_integer(total_copies, "Total copies")
                if total_copies < book.total_copies - book.available_copies:
                    raise ValueError("Cannot reduce total copies below borrowed copies")
                book.available_copies += (total_copies - book.total_copies)
                book.total_copies = total_copies
        except ValueError as e:
            raise ValueError(f"Error updating book: {str(e)}")

    def delete_book(self, book_id):
        try:
            book_id = validate_integer(book_id, "Book ID")
            if book_id not in self.books:
                raise ValueError("Book not found")
            
            book = self.books[book_id]
            if book.available_copies < book.total_copies:
                raise ValueError("Cannot delete book that is currently borrowed")
            
            del self.books[book_id]
        except ValueError as e:
            raise ValueError(f"Error deleting book: {str(e)}")

    def register_user(self, name, roll_number, email, role):
        try:
            user_id = len(self.users) + 1
            if role.lower() == "student":
                user = Student(user_id, name, roll_number, email)
            elif role.lower() == "faculty":
                user = Faculty(user_id, name, roll_number, email)
            else:
                raise ValueError("Invalid role. Must be 'student' or 'faculty'")
            
            # Check if roll number is already registered
            if any(u.roll_number == roll_number for u in self.users.values()):
                raise ValueError("Roll number already registered")
            
            self.users[user_id] = user
            return user_id
        except ValueError as e:
            raise ValueError(f"Error registering user: {str(e)}")

    def borrow_book(self, user_id, book_id):
        try:
            user_id = validate_integer(user_id, "User ID")
            book_id = validate_integer(book_id, "Book ID")
            
            if user_id not in self.users or book_id not in self.books:
                raise ValueError("Invalid user or book ID")

            user = self.users[user_id]
            book = self.books[book_id]

            if not user.can_borrow():
                raise ValueError(f"User has reached maximum borrowing limit ({Student.MAX_BOOKS} books)")

            if book.available_copies <= 0:
                raise ValueError("Book is not available")

            book.available_copies -= 1
            user.borrowed_books.append(book_id)

            # Create transaction
            self._last_transaction_id += 1
            transaction = Transaction(self._last_transaction_id, user_id, book_id, datetime.now())
            borrow_days = Student.BORROW_DAYS if isinstance(user, Student) else Faculty.BORROW_DAYS
            transaction.set_due_date(borrow_days)
            self.transactions.append(transaction)

            return self._last_transaction_id
        except ValueError as e:
            raise ValueError(f"Error borrowing book: {str(e)}")

    def return_book(self, transaction_id):
        try:
            transaction_id = validate_integer(transaction_id, "Transaction ID")
            transaction = next((t for t in self.transactions if t.transaction_id == transaction_id), None)
            if not transaction or transaction.status != "borrowed":
                raise ValueError("Invalid transaction ID or book already returned")

            user = self.users[transaction.user_id]
            book = self.books[transaction.book_id]
            return_date = datetime.now()

            # Calculate fine if any
            days_overdue = (return_date - transaction.due_date).days
            fine_amount = user.calculate_fine(days_overdue)

            # Update book and user status
            book.available_copies += 1
            user.borrowed_books.remove(transaction.book_id)

            # Update transaction
            transaction.complete_return(return_date, fine_amount)

            return fine_amount
        except ValueError as e:
            raise ValueError(f"Error returning book: {str(e)}")

    def view_transactions(self, user_id=None):
        try:
            if user_id is not None:
                user_id = validate_integer(user_id, "User ID")
                
            if not self.transactions:
                print("\nNo transactions found.")
                return

            print("\nTransaction History:")
            for trans in self.transactions:
                if user_id is None or trans.user_id == user_id:
                    user = self.users[trans.user_id]
                    book = self.books[trans.book_id]
                    print(f"\nTransaction ID: {trans.transaction_id}")
                    print(f"User: {user.name} ({user.role})")
                    print(f"Roll Number: {user.roll_number}")
                    print(f"Book: {book.title}")
                    print(str(trans))
        except ValueError as e:
            print(f"\nError viewing transactions: {str(e)}")
                
# Main Menu Functions
def print_menu():
    print("\n=== Library Management System ===")
    print("1. Add Book")
    print("2. View Books")
    print("3. Update Book")
    print("4. Delete Book")
    print("5. Register User")
    print("6. Borrow Book")
    print("7. Return Book")
    print("8. View Transactions")
    print("9. Exit")
    print("==============================")

def print_format_instructions():
    print("\nFormat Instructions:")
    print("- Name: Letters and spaces only, will be capitalized (e.g., John Smith)")
    print("- Roll Number: 2 letters followed by 3 digits (e.g., CS001)")
    print("- Email: Must end with @gmail.com")
    print("- Role: student or faculty")

def get_input(prompt, required=True):
    while True:
        value = input(prompt).strip()
        if value or not required:
            return value



def main():
    library = Library()
    
    while True:
        print_menu()
        choice = input("Enter your choice (1-9): ")

        try:
            if choice == '1':
                title = get_input("Enter book title: ")
                author = get_input("Enter author name: ")
                isbn = get_input("Enter ISBN: ")
                total_copies = get_input("Enter total copies: ")
                book_id = library.add_book(title, author, isbn, total_copies)
                print(f"\nBook added successfully with ID: {book_id}")

            elif choice == '2':
                library.view_books()

            elif choice == '3':
                book_id = get_input("Enter book ID: ")
                title = get_input("Enter new title (or press Enter to skip): ", required=False)
                author = get_input("Enter new author (or press Enter to skip): ", required=False)
                isbn = get_input("Enter new ISBN (or press Enter to skip): ", required=False)
                total_copies = get_input("Enter new total copies (or press Enter to skip): ", required=False)
                library.update_book(book_id, title, author, isbn, total_copies)
                print("\nBook updated successfully")

            elif choice == '4':
                book_id = get_input("Enter book ID: ")
                library.delete_book(book_id)
                print("\nBook deleted successfully")

            elif choice == '5':
                print_format_instructions()
                name = get_input("Enter user name: ")
                roll_number = get_input("Enter roll number (e.g., CS001): ")
                email = get_input("Enter email (must be @gmail.com): ")
                role = get_input("Enter role (student/faculty): ")
                user_id = library.register_user(name, roll_number, email, role)
                print(f"\nUser registered successfully with ID: {user_id}")

            elif choice == '6':
                user_id = get_input("Enter user ID: ")
                book_id = get_input("Enter book ID: ")
                transaction_id = library.borrow_book(user_id, book_id)
                print(f"\nBook borrowed successfully. Transaction ID: {transaction_id}")

            elif choice == '7':
                transaction_id = get_input("Enter transaction ID: ")
                fine = library.return_book(transaction_id)
                if fine > 0:
                    print(f"\nBook returned successfully. Fine amount: Rs.{fine}")
                else:
                    print("\nBook returned successfully")

            elif choice == '8':
                user_id = input("Enter user ID (or press Enter for all transactions): ").strip()
                library.view_transactions(user_id if user_id else None)

            elif choice == '9':
                print("\nThank you for using the Library Management System!")
                break

            else:
                print("\nInvalid choice. Please try again.")

        except ValueError as e:
            print(f"\nError: {str(e)}")
        except Exception as e:
            print(f"\nAn error occurred: {str(e)}")

        input("\nPress Enter to continue...")

if __name__ == "__main__":
    main()