import pickle
import csv
from lib2 import Library, Student, Faculty

# Load library data
lib = Library()

# Export students
with open('students.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['user_id', 'name', 'email', 'username', 'role', 'borrowed_books'])
    for user in lib.users.values():
        if isinstance(user, Student):
            writer.writerow([
                user.user_id,
                user.name,
                user.email,
                user.username,
                user.role,
                ';'.join(user.borrowed_books)
            ])

# Export faculty
with open('faculty.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['user_id', 'name', 'email', 'username', 'role', 'borrowed_books'])
    for user in lib.users.values():
        if isinstance(user, Faculty):
            writer.writerow([
                user.user_id,
                user.name,
                user.email,
                user.username,
                user.role,
                ';'.join(user.borrowed_books)
            ])

print('Export complete: students.csv and faculty.csv')
