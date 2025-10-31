"""
Export users into an Excel workbook with separate sheets for Students, Faculty and Admins.
Falls back to CSV files if pandas is not installed.

Run:
    python export_users_xlsx.py

Produces: users.xlsx (or students.csv, faculty.csv, admins.csv as fallback)
"""

from lib2 import Library, Student, Faculty, Admin
import csv
import os

OUT_XLSX = 'users.xlsx'
OUT_STUDENTS_CSV = 'students.csv'
OUT_FACULTY_CSV = 'faculty.csv'
OUT_ADMINS_CSV = 'admins.csv'


def as_row(user):
    return {
        'user_id': user.user_id,
        'name': user.name,
        'email': user.email,
        'username': user.username,
        # include password (stored on user as _password)
        'password': getattr(user, '_password', ''),
        'role': user.role,
        'borrowed_books': ';'.join(user.borrowed_books) if getattr(user, 'borrowed_books', None) else ''
    }


def export_to_excel(lib: Library):
    try:
        import pandas as pd
    except Exception:
        print('pandas not available; falling back to CSV output')
        export_to_csv(lib)
        return

    students = []
    faculty = []
    admins = []

    for user in lib.users.values():
        row = as_row(user)
        if isinstance(user, Student):
            students.append(row)
        elif isinstance(user, Faculty):
            faculty.append(row)
        elif isinstance(user, Admin):
            admins.append(row)

    with pd.ExcelWriter(OUT_XLSX, engine='xlsxwriter') as writer:
        if students:
            pd.DataFrame(students).to_excel(writer, sheet_name='Students', index=False)
        else:
            # write empty sheet with headers (include password)
            pd.DataFrame(columns=['user_id','name','email','username','password','role','borrowed_books']).to_excel(writer, sheet_name='Students', index=False)

        if faculty:
            pd.DataFrame(faculty).to_excel(writer, sheet_name='Faculty', index=False)
        else:
            pd.DataFrame(columns=['user_id','name','email','username','password','role','borrowed_books']).to_excel(writer, sheet_name='Faculty', index=False)

        if admins:
            pd.DataFrame(admins).to_excel(writer, sheet_name='Admins', index=False)
        else:
            pd.DataFrame(columns=['user_id','name','email','username','password','role','borrowed_books']).to_excel(writer, sheet_name='Admins', index=False)

    print(f'Exported workbook: {OUT_XLSX}')


def export_to_csv(lib: Library):
    # students
    with open(OUT_STUDENTS_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['user_id','name','email','username','password','role','borrowed_books'])
        writer.writeheader()
        for user in lib.users.values():
            if isinstance(user, Student):
                writer.writerow(as_row(user))
    # faculty
    with open(OUT_FACULTY_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['user_id','name','email','username','password','role','borrowed_books'])
        writer.writeheader()
        for user in lib.users.values():
            if isinstance(user, Faculty):
                writer.writerow(as_row(user))
    # admins
    with open(OUT_ADMINS_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['user_id','name','email','username','password','role','borrowed_books'])
        writer.writeheader()
        for user in lib.users.values():
            if isinstance(user, Admin):
                writer.writerow(as_row(user))

    print(f'Exported CSVs: {OUT_STUDENTS_CSV}, {OUT_FACULTY_CSV}, {OUT_ADMINS_CSV}')


if __name__ == '__main__':
    lib = Library()
    export_to_excel(lib)
