from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path
from datetime import datetime
import re

app = Flask(__name__)
app.secret_key = "change-this-demo-secret"
DB_PATH = Path(__file__).with_name("banking.db")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with db() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS accounts (
            account_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL,
            account_number TEXT NOT NULL UNIQUE,
            account_type TEXT NOT NULL,
            balance REAL NOT NULL DEFAULT 0 CHECK(balance >= 0),
            created_at TEXT NOT NULL,
            FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
        );
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_id INTEGER NOT NULL,
            transaction_type TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            description TEXT,
            transaction_date TEXT NOT NULL,
            FOREIGN KEY(account_id) REFERENCES accounts(account_id)
        );
        """)

@app.route("/")
def index():
    with db() as con:
        customers = con.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        accounts = con.execute("SELECT COUNT(*) FROM accounts").fetchone()[0]
        balance = con.execute("SELECT COALESCE(SUM(balance),0) FROM accounts").fetchone()[0]
        txns = con.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
        recent = con.execute("""SELECT t.*, a.account_number, c.full_name
          FROM transactions t JOIN accounts a ON a.account_id=t.account_id
          JOIN customers c ON c.customer_id=a.customer_id
          ORDER BY t.transaction_id DESC LIMIT 6""").fetchall()
        customer_totals = con.execute("""SELECT c.customer_id, c.full_name,
          COUNT(a.account_id) AS account_count,
          COALESCE(SUM(a.balance), 0) AS total_balance
          FROM customers c
          LEFT JOIN accounts a ON a.customer_id = c.customer_id
          GROUP BY c.customer_id
          ORDER BY total_balance DESC, c.full_name""").fetchall()
    return render_template("index.html", customers=customers, accounts=accounts, balance=balance, txns=txns, recent=recent, customer_totals=customer_totals)

@app.route("/customers", methods=["GET", "POST"])
def customers():
    if request.method == "POST":
        name, email, phone, address = [request.form.get(k, "").strip() for k in ("full_name","email","phone","address")]
        if not all([name,email,phone,address]) or not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
            flash("Enter all customer details and a valid email.", "error")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO customers(full_name,email,phone,address,created_at) VALUES(?,?,?,?,?)",
                                (name,email,phone,address,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
                flash("Customer added successfully.", "success")
            except sqlite3.IntegrityError:
                flash("This email is already registered.", "error")
        return redirect(url_for("customers"))
    with db() as con:
        rows = con.execute("SELECT * FROM customers ORDER BY customer_id DESC").fetchall()
    return render_template("customers.html", customers=rows)

@app.route("/accounts", methods=["GET", "POST"])
def accounts():
    if request.method == "POST":
        cid = request.form.get("customer_id")
        kind = request.form.get("account_type")
        try:
            opening = float(request.form.get("opening_balance", "0"))
            if opening < 0: raise ValueError()
            with db() as con:
                exists = con.execute("SELECT customer_id FROM customers WHERE customer_id=?", (cid,)).fetchone()
                if not exists: raise ValueError()
                number = str(1000000000 + int(datetime.now().timestamp() * 1000) % 8999999999)
                con.execute("INSERT INTO accounts(customer_id,account_number,account_type,balance,created_at) VALUES(?,?,?,?,?)",
                            (cid,number,kind,opening,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            flash(f"Account created. Account number: {number}", "success")
        except (ValueError, TypeError, sqlite3.IntegrityError):
            flash("Please enter a valid customer and non-negative opening balance.", "error")
        return redirect(url_for("accounts"))
    with db() as con:
        people = con.execute("SELECT * FROM customers ORDER BY full_name").fetchall()
        rows = con.execute("""SELECT a.*, c.full_name FROM accounts a
                           JOIN customers c ON c.customer_id=a.customer_id
                           ORDER BY a.account_id DESC""").fetchall()
    return render_template("accounts.html", customers=people, accounts=rows)

@app.route("/transactions", methods=["GET", "POST"])
def transactions():
    if request.method == "POST":
        account_id = request.form.get("account_id")
        kind = request.form.get("transaction_type")
        description = request.form.get("description", "").strip()
        try:
            amount = round(float(request.form.get("amount", "0")), 2)
            if amount <= 0 or kind not in ("Deposit", "Withdrawal"): raise ValueError()
            with db() as con:
                account = con.execute("SELECT * FROM accounts WHERE account_id=?", (account_id,)).fetchone()
                if not account: raise ValueError()
                if kind == "Withdrawal" and account["balance"] < amount:
                    flash("Insufficient demo account balance. Withdrawal was not processed.", "error")
                    return redirect(url_for("transactions"))
                new_balance = account["balance"] + amount if kind == "Deposit" else account["balance"] - amount
                con.execute("UPDATE accounts SET balance=? WHERE account_id=?", (new_balance, account_id))
                con.execute("""INSERT INTO transactions(account_id,transaction_type,amount,description,transaction_date)
                               VALUES(?,?,?,?,?)""",
                            (account_id,kind,amount,description,datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            flash(f"{kind} of ₹{amount:.2f} completed in the demo.", "success")
        except (ValueError, TypeError):
            flash("Enter a valid account and amount greater than zero.", "error")
        return redirect(url_for("transactions"))
    with db() as con:
        accs = con.execute("""SELECT a.*, c.full_name FROM accounts a JOIN customers c
                            ON c.customer_id=a.customer_id ORDER BY a.account_number""").fetchall()
        rows = con.execute("""SELECT t.*, a.account_number, c.full_name FROM transactions t
                            JOIN accounts a ON a.account_id=t.account_id
                            JOIN customers c ON c.customer_id=a.customer_id
                            ORDER BY t.transaction_id DESC""").fetchall()
    return render_template("transactions.html", accounts=accs, transactions=rows)

@app.route("/account/<int:account_id>")
def account_detail(account_id):
    with db() as con:
        account = con.execute("""SELECT a.*, c.full_name,c.email,c.phone FROM accounts a
                               JOIN customers c ON c.customer_id=a.customer_id WHERE a.account_id=?""",
                              (account_id,)).fetchone()
        rows = con.execute("SELECT * FROM transactions WHERE account_id=? ORDER BY transaction_id DESC",
                           (account_id,)).fetchall()
    if not account:
        flash("Account not found.", "error")
        return redirect(url_for("accounts"))
    return render_template("account_detail.html", account=account, transactions=rows)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
