from flask import Flask, render_template, request, redirect, session, url_for, flash
import json
import os

app = Flask(__name__)
app.secret_key = "atm_simulator_secret_key"
DATA_FILE = "accounts.json"

# ---------------------- Entity Classes ----------------------

class Account:
    def __init__(self, account_number, pin, balance=0, transactions=None):
        self.account_number = account_number
        self.pin = pin
        self.balance = balance
        self.transactions = transactions or []

    def add_transaction(self, description):
        self.transactions.append(description)

    def to_dict(self):
        return {
            "account_number": self.account_number,
            "pin": self.pin,
            "balance": self.balance,
            "transactions": self.transactions
        }

class Technician:
    def __init__(self, tech_id, name, phone):
        self.__id = tech_id
        self.__name = name
        self.__phone = phone

    @property
    def id(self):
        return self.__id

    @property
    def name(self):
        return self.__name

    @property
    def phone(self):
        return self.__phone

    def _diagnose(self):
        return f"Teknisi Tersedia."

    def _maintain(self):
        return f"Teknisi melakukan perbaikan dan pemeliharaan."

class Bank:
    def __init__(self, name, location):
        self.name = name
        self.location = location
        self.__accounts = {}

    def add_account(self, account: Account):
        self.__accounts[account.account_number] = account

    def get_account(self, account_number):
        return self.__accounts.get(account_number)

    def get_all_accounts(self):
        return self.__accounts

    def set_accounts(self, accounts):
        self.__accounts = accounts

# ---------------------- Helper Functions ----------------------

def load_accounts():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as file:
        try:
            data = json.load(file)
            return {
                acc["account_number"]: Account(
                    acc["account_number"],
                    acc["pin"],
                    acc["balance"],
                    acc.get("transactions", [])
                )
                for acc in data
            }
        except json.JSONDecodeError:
            return {}

def save_accounts(accounts):
    with open(DATA_FILE, "w") as file:
        json.dump([acc.to_dict() for acc in accounts.values()], file, indent=4)

# ---------------------- Initialization ----------------------

accounts_data = load_accounts()
bank = Bank("Bank ABC", "Jakarta")
bank.set_accounts(accounts_data)

# ---------------------- Routes ----------------------

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["POST"])
def register():
    account_number = request.form["account_number"]
    pin = request.form["pin"]
    balance = float(request.form.get("balance", 0))
    if bank.get_account(account_number):
        flash("Akun sudah ada!")
    else:
        new_account = Account(account_number, pin, balance)
        bank.add_account(new_account)
        save_accounts(bank.get_all_accounts())
        flash("Akun berhasil dibuat!")
    return redirect(url_for("index"))

@app.route("/login", methods=["POST"])
def login():
    account_number = request.form["account_number"]
    pin = request.form["pin"]
    account = bank.get_account(account_number)
    if account and account.pin == pin:
        session["user"] = account_number
        flash("Login berhasil!")
        return redirect(url_for("dashboard"))
    flash("Login gagal. Cek akun atau PIN.")
    return redirect(url_for("index"))

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("index"))
    account = bank.get_account(session["user"])
    return render_template("dashboard.html", account=account)

@app.route("/action", methods=["POST"])
def action():
    if "user" not in session:
        return redirect(url_for("index"))

    account = bank.get_account(session["user"])
    action_type = request.form["action"]
    message = ""

    if action_type == "deposit":
        amount = float(request.form["amount"])
        if amount > 0:
            account.balance += amount
            message = f"Berhasil menyetor Rp{amount}"
            account.add_transaction(f"Setor: +Rp{amount}")
        else:
            message = "Jumlah setor harus lebih dari 0."

    elif action_type == "withdraw":
        amount = float(request.form["amount"])
        if 0 < amount <= account.balance:
            account.balance -= amount
            message = f"Berhasil menarik Rp{amount}"
            account.add_transaction(f"Tarik: -Rp{amount}")
        elif amount > account.balance:
            message = "Saldo tidak mencukupi."
        else:
            message = "Jumlah tarik harus lebih dari 0."

    elif action_type == "transfer":
        recipient_id = request.form["recipient"]
        amount = float(request.form["amount"])
        recipient = bank.get_account(recipient_id)
        if recipient and amount > 0 and amount <= account.balance:
            account.balance -= amount
            recipient.balance += amount
            message = f"Transfer Rp{amount} ke {recipient_id} berhasil!"
            account.add_transaction(f"Transfer ke {recipient_id}: -Rp{amount}")
            recipient.add_transaction(f"Transfer dari {account.account_number}: +Rp{amount}")
        elif not recipient:
            message = "Akun penerima tidak ditemukan."
        else:
            message = "Transfer gagal. Cek saldo atau jumlah."

    save_accounts(bank.get_all_accounts())
    return render_template("message.html", message=message)

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("index"))

@app.context_processor
def inject_globals():
    technician = Technician("T001", "Budi", "08123456789")
    technician_status = technician._diagnose()
    return dict(
        bank=bank,
        technician=technician,
        technician_status=technician_status
    )

# ---------------------- Run ----------------------

if __name__ == "__main__":
    app.run(debug=True)
