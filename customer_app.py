import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash, g, get_flashed_messages

app = Flask(__name__)
app.secret_key = 'your-secret-key'
DATABASE = 'customers.db'

db_initialized = False


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


def init_db():
    import os
    if not os.path.exists(DATABASE):
        db = sqlite3.connect(DATABASE)
        db.execute('''
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                company TEXT NOT NULL,
                dob TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_employee_id ON customers(employee_id)')
        db.execute('CREATE INDEX IF NOT EXISTS idx_name ON customers(name)')
        db.execute('CREATE INDEX IF NOT EXISTS idx_company ON customers(company)')
        db.execute('CREATE INDEX IF NOT EXISTS idx_email ON customers(email)')
        db.commit()
        db.close()
    else:
        # Add employee_id column if it doesn't exist (without UNIQUE constraint for existing tables)
        db = sqlite3.connect(DATABASE)
        cursor = db.execute("PRAGMA table_info(customers)")
        columns = [row[1] for row in cursor.fetchall()]
        if 'employee_id' not in columns:
            db.execute('ALTER TABLE customers ADD COLUMN employee_id TEXT')
            db.execute('CREATE INDEX IF NOT EXISTS idx_employee_id ON customers(employee_id)')
            db.commit()
        db.close()


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


# Initialize database on startup
init_db()


def generate_employee_id():
    """Generate a unique 6-digit employee ID"""
    import random
    db = get_db()
    while True:
        employee_id = f"{random.randint(100000, 999999)}"
        existing = db.execute('SELECT id FROM customers WHERE employee_id = ?', (employee_id,)).fetchone()
        if not existing:
            return employee_id


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        company = request.form.get('company', '').strip()
        dob = request.form.get('dob', '').strip()

        if not name or not email or not phone or not address or not company or not dob:
            flash('All fields are required', 'error')
            return redirect(url_for('index'))

        db = get_db()
        employee_id = generate_employee_id()

        try:
            db.execute(
                'INSERT INTO customers (employee_id, name, email, phone, address, company, dob) VALUES (?, ?, ?, ?, ?, ?, ?)',
                (employee_id, name, email, phone, address, company, dob)
            )
            db.commit()
            flash(f'Customer added successfully! Employee ID: {employee_id}', 'success')
        except sqlite3.Error as e:
            flash(f'Database error: {str(e)}', 'error')
        return redirect(url_for('index'))

    flashed = get_flashed_messages(with_categories=True)
    unique = []
    seen = set()
    for category, message in flashed:
        if message not in seen:
            seen.add(message)
            unique.append((category, message))

    return render_template('customer_form.html', flashed_messages=unique)


@app.route('/edit/<int:customer_id>', methods=['GET', 'POST'])
def edit(customer_id):
    db = get_db()
    customer = db.execute('SELECT * FROM customers WHERE id = ?', (customer_id,)).fetchone()
    if not customer:
        flash('Customer not found', 'error')
        return redirect(url_for('customers'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        company = request.form.get('company', '').strip()
        dob = request.form.get('dob', '').strip()

        if not name or not email or not phone or not address or not company or not dob:
            flash('All fields are required', 'error')
            return redirect(url_for('edit', customer_id=customer_id))

        db.execute(
            'UPDATE customers SET name=?, email=?, phone=?, address=?, company=?, dob=? WHERE id=?',
            (name, email, phone, address, company, dob, customer_id)
        )
        db.commit()
        flash('Customer updated successfully', 'success')
        return redirect(url_for('customers'))

    flashed = get_flashed_messages(with_categories=True)
    unique = []
    seen = set()
    for category, message in flashed:
        if message not in seen:
            seen.add(message)
            unique.append((category, message))

    return render_template('customer_form.html', customer=customer, edit=True, flashed_messages=unique)


@app.route('/delete/<int:customer_id>', methods=['POST'])
def delete(customer_id):
    db = get_db()
    customer = db.execute('SELECT * FROM customers WHERE id = ?', (customer_id,)).fetchone()
    if not customer:
        flash('Customer not found', 'error')
        return redirect(url_for('customers'))

    db.execute('DELETE FROM customers WHERE id = ?', (customer_id,))
    db.commit()
    flash('Customer deleted successfully', 'success')
    return redirect(url_for('customers'))
    q_employee_id = request.args.get('employee_id', '').strip()
    q_name = request.args.get('name', '').strip()
    q_company = request.args.get('company', '').strip()
    q_email = request.args.get('email', '').strip()

    db = get_db()
    query = 'SELECT * FROM customers WHERE 1=1'
    params = []

    if q_employee_id:
        query += ' AND employee_id LIKE ?'
        params.append('%' + q_employee_id + '%')
    if q_name:
        query += ' AND name LIKE ?'
        params.append('%' + q_name + '%')
    if q_company:
        query += ' AND company LIKE ?'
        params.append('%' + q_company + '%')
    if q_email:
        query += ' AND email LIKE ?'
        params.append('%' + q_email + '%')

    query += ' ORDER BY created_at DESC'
    cursor = db.execute(query, params)
    customers_list = cursor.fetchall()

    return render_template('customer_list.html', customers=customers_list, employee_id=q_employee_id, name=q_name, company=q_company, email=q_email)


if __name__ == '__main__':
    app.run(debug=True)
