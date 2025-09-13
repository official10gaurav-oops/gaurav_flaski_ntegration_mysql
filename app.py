from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector

app = Flask(__name__)
app.secret_key = "library_secret_key"

# DB connection
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="226023",
        database="library_db"
    )

# ✅ Login
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user'] = user['username']
            session['role'] = user['role']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error="Invalid username or password")
    return render_template('login.html')

# ✅ Dashboard (Displays books)
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM books")
    books = cursor.fetchall()
    conn.close()

    return render_template('dashboard.html', books=books, role=session['role'])

# ✅ Add Book (Admin only)
@app.route('/add', methods=['GET', 'POST'])
def add_book():
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        isbn = request.form['isbn']
        copies = request.form['copies']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO books (title, author, isbn, copies) VALUES (%s, %s, %s, %s)",
                       (title, author, isbn, copies))
        conn.commit()
        conn.close()
        return redirect(url_for('dashboard'))
    return render_template('add_book.html')

# ✅ Delete Book (Admin only)
@app.route('/delete/<int:book_id>')
def delete_book(book_id):
    if 'user' not in session or session['role'] != 'admin':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM books WHERE id=%s", (book_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

# ✅ Borrow Book (Student only)
@app.route('/borrow/<int:book_id>')
def borrow_book(book_id):
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT copies FROM books WHERE id=%s", (book_id,))
    copies = cursor.fetchone()[0]

    if copies > 0:
        cursor.execute("UPDATE books SET copies=copies-1 WHERE id=%s", (book_id,))
        cursor.execute("INSERT INTO borrow_records (user, book_id) VALUES (%s, %s)", (session['user'], book_id))
        conn.commit()

    conn.close()
    return redirect(url_for('dashboard'))

# ✅ Return Book (Student only)
@app.route('/return/<int:record_id>')
def return_book(record_id):
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT book_id FROM borrow_records WHERE id=%s AND return_date IS NULL", (record_id,))
    record = cursor.fetchone()

    if record:
        book_id = record['book_id']
        cursor.execute("UPDATE books SET copies=copies+1 WHERE id=%s", (book_id,))
        cursor.execute("UPDATE borrow_records SET return_date=NOW() WHERE id=%s", (record_id,))
        conn.commit()

    conn.close()
    return redirect(url_for('my_books'))

# ✅ Student → My Books
@app.route('/my_books')
def my_books():
    if 'user' not in session or session['role'] != 'student':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT br.id, b.title, b.author, br.borrow_date, br.return_date
        FROM borrow_records br
        JOIN books b ON br.book_id=b.id
        WHERE br.user=%s
    """, (session['user'],))
    records = cursor.fetchall()
    conn.close()
    return render_template('my_books.html', records=records)

# ✅ Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
