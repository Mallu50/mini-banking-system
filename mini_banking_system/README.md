# Mini Banking System

A beginner-friendly **banking simulation mini project** using Python Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Dashboard with customer, account, balance and transaction summaries
- Add and view customers
- Create Savings or Current accounts
- Deposit and withdraw money in a simulated account
- Prevent withdrawals greater than the available balance
- Account details and transaction history
- SQLite database is created automatically as `banking.db`
- Demo customer/account are inserted on first run

## Requirements
- Python 3.9+
- VS Code (recommended)

## Run on Windows
1. Extract the ZIP file.
2. Open the extracted `mini_banking_system` folder in VS Code.
3. Open Terminal in that folder.
4. Create a virtual environment (optional but recommended):
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```
5. Install packages:
   ```powershell
   pip install -r requirements.txt
   ```
6. Start the project:
   ```powershell
   python app.py
   ```
7. Open `http://127.0.0.1:5000` in your browser.

## Demo data
On the first run:
- Customer: Demo Customer
- Email: demo@example.com
- Account number: 1000000001
- Opening balance: ₹5,000

## Project structure
```text
mini_banking_system/
├── app.py
├── requirements.txt
├── README.md
├── banking.db          # created automatically after first run
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── customers.html
│   ├── accounts.html
│   ├── transactions.html
│   └── account_detail.html
└── static/
    └── style.css
```

## Main modules
1. Customer Management: stores name, email, phone and address.
2. Account Management: creates savings/current accounts and maintains balances.
3. Transaction Management: records deposits and withdrawals with date/time.
4. Dashboard: displays a quick overview and recent transactions.

## Database tables
- `customers(customer_id, full_name, email, phone, address, created_at)`
- `accounts(account_id, customer_id, account_number, account_type, balance, created_at)`
- `transactions(transaction_id, account_id, transaction_type, amount, description, transaction_date)`

## Important note
This is an **educational local simulation only**. It is not connected to a real bank and must not be used for real money, payments, credentials, or financial records. For a real banking system, professional security, identity verification, audit controls and regulatory compliance are required.
