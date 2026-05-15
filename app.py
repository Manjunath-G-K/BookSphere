import sqlite3
import os
from flask import Flask, render_template, request, jsonify
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
DB_NAME = "booksphere_master.db"

def init_db():
    db_exists = os.path.exists(DB_NAME)
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    if not db_exists:
        
        cursor.execute('''CREATE TABLE books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT, author TEXT, category TEXT, mood_tag TEXT, available BOOLEAN)''')

        cursor.execute('''CREATE TABLE students (
            id TEXT PRIMARY KEY,
            name TEXT,
            password TEXT,
            trust_score INTEGER DEFAULT 100,
            total_fines INTEGER DEFAULT 0)''')

        cursor.execute('''CREATE TABLE transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER,
            student_id TEXT,
            borrow_date TEXT,
            due_date TEXT,
            return_date TEXT,
            fine_incurred INTEGER DEFAULT 0,
            status TEXT DEFAULT 'ACTIVE',
            renewed BOOLEAN DEFAULT 0,
            FOREIGN KEY(book_id) REFERENCES books(id),
            FOREIGN KEY(student_id) REFERENCES students(id))''')

        cursor.execute('''CREATE TABLE reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER,
            student_id TEXT,
            reservation_date TEXT,
            status TEXT DEFAULT 'PENDING',
            FOREIGN KEY(book_id) REFERENCES books(id),
            FOREIGN KEY(student_id) REFERENCES students(id))''')

        
        data = {
            "Tech & Coding": [
                ("Clean Code", "Robert Martin", "Deep Learning"), ("Python Crash Course", "Eric Matthes", "Beginner Friendly"),
                ("The Pragmatic Programmer", "Andrew Hunt", "Deep Learning"), ("Eloquent JavaScript", "Marijn Haverbeke", "Exam Prep"),
                ("Grokking Algorithms", "Aditya Bhargava", "Quick Read"), ("Design Patterns", "Gang of Four", "Deep Learning")
            ],
            "Self Help": [
                ("Atomic Habits", "James Clear", "Motivation"), ("Deep Work", "Cal Newport", "Focus"),
                ("The 5AM Club", "Robin Sharma", "Motivation"), ("Can't Hurt Me", "David Goggins", "Motivation"),
                ("Show Your Work", "Austin Kleon", "Quick Read"), ("Think Like a Monk", "Jay Shetty", "Motivation")
            ],
            "Fiction": [
                ("The Alchemist", "Paulo Coelho", "Quick Read"), ("1984", "George Orwell", "Deep Learning"),
                ("The Great Gatsby", "F. Scott Fitzgerald", "Classic"), ("The Hobbit", "J.R.R. Tolkien", "Adventure"),
                ("Catcher in the Rye", "J.D. Salinger", "Classic"), ("Life of Pi", "Yann Martel", "Adventure")
            ],
            "Finance": [
                ("Psychology of Money", "Morgan Housel", "Quick Read"), ("Rich Dad Poor Dad", "Robert Kiyosaki", "Beginner Friendly"),
                ("The Intelligent Investor", "Benjamin Graham", "Deep Learning"), ("Coffee Can Investing", "Saurabh Mukherjea", "Exam Prep"),
                ("The Richest Man in Babylon", "George Clason", "Quick Read"), ("Common Stocks", "Philip Fisher", "Deep Learning")
            ],
            "History": [
                ("Sapiens", "Yuval Noah Harari", "Deep Learning"), ("The Anarchy", "William Dalrymple", "Deep Learning"),
                ("Guns, Germs, and Steel", "Jared Diamond", "Exam Prep"), ("Discovery of India", "Jawaharlal Nehru", "Classic"),
                ("A Brief History of Time", "Stephen Hawking", "Science"), ("The Silk Roads", "Peter Frankopan", "Deep Learning")
            ]
        }

        for category, books in data.items():
            for title, author, mood in books:
                cursor.execute('INSERT INTO books (title, author, category, mood_tag, available) VALUES (?, ?, ?, ?, 1)',
                               (title, author, category, mood))

        
        default_pw = generate_password_hash('password123')
        cursor.execute('INSERT INTO students (id, name, password) VALUES (?, ?, ?)', ('UBDT-001', 'Ajay Bhairnallikar', default_pw))
        
        conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    conn = get_db_connection()
    categories = conn.execute('SELECT DISTINCT category FROM books').fetchall()
    moods = conn.execute('SELECT DISTINCT mood_tag FROM books').fetchall()
    conn.close()
    return render_template('index.html', categories=categories, moods=moods)

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    student_id = data.get('student_id')
    name = data.get('name')
    password = data.get('password')

    if not student_id or not name or not password:
        return jsonify({"error": "All fields are required"}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long"}), 400

    conn = get_db_connection()
    existing = conn.execute('SELECT id FROM students WHERE id = ?', (student_id,)).fetchone()
    
    if existing:
        conn.close()
        return jsonify({"error": "Student ID already registered"}), 400

    hashed_pw = generate_password_hash(password)
    conn.execute('INSERT INTO students (id, name, password) VALUES (?, ?, ?)', (student_id, name, hashed_pw))
    conn.commit()
    conn.close()
    
    return jsonify({"message": "Registration successful. You can now log in."})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    student_id = data.get('student_id')
    password = data.get('password')

    conn = get_db_connection()
    student = conn.execute('SELECT * FROM students WHERE id = ?', (student_id,)).fetchone()
    conn.close()

    if not student:
        return jsonify({"error": "not_found", "message": "Student ID not found."}), 404

    if check_password_hash(student['password'], password):
        return jsonify({"message": "Login successful"})
    
    return jsonify({"error": "invalid_password", "message": "Incorrect password."}), 401

@app.route('/api/books')
def get_books():
    category = request.args.get('category')
    mood = request.args.get('mood')
    query = request.args.get('q')

    conn = get_db_connection()
    sql = 'SELECT * FROM books WHERE 1=1'
    params = []

    if category:
        sql += ' AND category = ?'
        params.append(category)
    if mood:
        sql += ' AND mood_tag = ?'
        params.append(mood)
    if query:
        sql += ' AND (title LIKE ? OR author LIKE ?)'
        params.extend([f'%{query}%', f'%{query}%'])

    books = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(b) for b in books])

@app.route('/api/student/<student_id>')
def get_student(student_id):
    conn = get_db_connection()
    student = conn.execute('SELECT id, name, trust_score, total_fines FROM students WHERE id = ?', (student_id,)).fetchone()
    
    if not student:
        conn.close()
        return jsonify({"error": "Student not found"}), 404

    active_borrows = conn.execute('''
        SELECT t.id as transaction_id, b.title, t.borrow_date, t.due_date, t.renewed 
        FROM transactions t JOIN books b ON t.book_id = b.id 
        WHERE t.student_id = ? AND t.status = 'ACTIVE'
    ''', (student_id,)).fetchall()

    fav_category_row = conn.execute('''
        SELECT b.category, COUNT(b.category) as count 
        FROM transactions t JOIN books b ON t.book_id = b.id 
        WHERE t.student_id = ? 
        GROUP BY b.category ORDER BY count DESC LIMIT 1
    ''', (student_id,)).fetchone()
    
    fav_category = fav_category_row['category'] if fav_category_row else "No data yet"
    
    conn.close()
    
    return jsonify({
        "student": dict(student), 
        "borrows": [dict(row) for row in active_borrows],
        "favorite_category": fav_category
    })

@app.route('/api/borrow', methods=['POST'])
def borrow_book():
    data = request.json
    student_id = data['student_id']
    book_id = data['book_id']

    conn = get_db_connection()
    
    book = conn.execute('SELECT available FROM books WHERE id = ?', (book_id,)).fetchone()
    if not book or not book['available']:
        return jsonify({"error": "Book unavailable"}), 400

    student = conn.execute('SELECT trust_score FROM students WHERE id = ?', (student_id,)).fetchone()
    
    grace_days = 2 if student['trust_score'] > 110 else 0
    borrow_date = datetime.now()
    due_date = borrow_date + timedelta(days=14 + grace_days)

    conn.execute('UPDATE books SET available = 0 WHERE id = ?', (book_id,))
    conn.execute('INSERT INTO transactions (book_id, student_id, borrow_date, due_date) VALUES (?, ?, ?, ?)', 
                 (book_id, student_id, borrow_date.strftime('%Y-%m-%d'), due_date.strftime('%Y-%m-%d')))
    
    conn.commit()
    conn.close()
    return jsonify({"message": "Success", "due_date": due_date.strftime('%Y-%m-%d')})

@app.route('/api/renew', methods=['POST'])
def renew_book():
    data = request.json
    transaction_id = data['transaction_id']

    conn = get_db_connection()
    t = conn.execute('SELECT * FROM transactions WHERE id = ? AND status = "ACTIVE"', (transaction_id,)).fetchone()
    
    if not t:
        return jsonify({"error": "Transaction not found"}), 404
        
    if t['renewed']:
        return jsonify({"error": "Book already renewed once"}), 400

    current_due = datetime.strptime(t['due_date'], '%Y-%m-%d')
    new_due = current_due + timedelta(days=7)
    
    conn.execute('UPDATE transactions SET due_date = ?, renewed = 1 WHERE id = ?', 
                 (new_due.strftime('%Y-%m-%d'), transaction_id))
                 
    conn.commit()
    conn.close()
    return jsonify({"message": "Renewed successfully", "new_due_date": new_due.strftime('%Y-%m-%d')})

@app.route('/api/reserve', methods=['POST'])
def reserve_book():
    data = request.json
    student_id = data['student_id']
    book_id = data['book_id']

    conn = get_db_connection()
    
    existing = conn.execute('SELECT id FROM reservations WHERE book_id = ? AND student_id = ? AND status = "PENDING"', 
                            (book_id, student_id)).fetchone()
    if existing:
        return jsonify({"error": "You already reserved this book"}), 400
        
    reservation_date = datetime.now().strftime('%Y-%m-%d')
    conn.execute('INSERT INTO reservations (book_id, student_id, reservation_date) VALUES (?, ?, ?)', 
                 (book_id, student_id, reservation_date))
                 
    conn.commit()
    conn.close()
    return jsonify({"message": "Book reserved successfully. We will hold it when returned."})

@app.route('/api/return', methods=['POST'])
def return_book():
    data = request.json
    transaction_id = data['transaction_id']

    conn = get_db_connection()
    t = conn.execute('SELECT * FROM transactions WHERE id = ? AND status = "ACTIVE"', (transaction_id,)).fetchone()
    
    if not t:
        return jsonify({"error": "Transaction not found"}), 404

    return_date = datetime.now()
    due_date = datetime.strptime(t['due_date'], '%Y-%m-%d')
    
    days_late = (return_date - due_date).days
    fine = 0
    trust_change = 5 

    if days_late > 0:
        fine = days_late * 10 
        trust_change = -(days_late * 5) 

    conn.execute('UPDATE books SET available = 1 WHERE id = ?', (t['book_id'],))
    conn.execute('UPDATE transactions SET status = "RETURNED", return_date = ?, fine_incurred = ? WHERE id = ?', 
                 (return_date.strftime('%Y-%m-%d'), fine, transaction_id))
    conn.execute('UPDATE students SET trust_score = trust_score + ?, total_fines = total_fines + ? WHERE id = ?', 
                 (trust_change, fine, t['student_id']))

    conn.commit()
    conn.close()
    return jsonify({"message": "Returned successfully", "fine": fine, "trust_change": trust_change})

if __name__ == '__main__':
    init_db()
    app.run(debug=True)