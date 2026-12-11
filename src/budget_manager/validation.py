from budget_manager.models import KINDS, CATEGORIES, CURRENCIES, Transaction

def validate_id(raw_t_id):
    transaction_id = raw_t_id.strip()
    if transaction_id == "" or transaction_id[0] != "T" or transaction_id[1:].isdigit() == False:
        raise ValueError("Please enter a valid Transaction ID in T000 format.")
    return transaction_id

def validate_date(raw_date):
    date = raw_date.strip()
    date_parts = date.split("-")
    if len(date_parts) != 3 or date_parts[0].isdigit() == False or date_parts[1].isdigit() == False or date_parts[2].isdigit() == False or (len(date_parts[0]) != 4 or len(date_parts[1]) != 2 or len(date_parts[2]) != 2):
        raise ValueError("Please enter valid date format (YYYY-MM-DD).")
    month = int(date_parts[1])
    if month > 12 or month < 1:
        raise ValueError("Month must be between 1 and 12.")
    day = int(date_parts[2])
    year = int(date_parts[0])
    days_per_mo = [31,28,31,30,31,30,31,31,30,31,30,31]
    max_day = days_per_mo[month - 1]
    if month == 2 and year % 4 == 0: #this is for leap years
        max_day = 29
    if day < 1 or day > max_day:
        raise ValueError(f"Day must be between 1 and {max_day} in month {month}.")
    return date

def validate_amount(raw_amount):
    try:
        amount = float(raw_amount)
    except ValueError:
       raise ValueError("Amount must be a number.")
    if amount <= 0:
        raise ValueError("Please enter a positive amount.")
    if not amount < float("inf"):
        raise ValueError("Amount must be a finite number")
    return amount


def validate_choice(raw_value, allowed, field_name):
    value = raw_value.strip().lower()
    if field_name == "currency":
        value = value.upper()
    if value not in allowed:
        raise ValueError(f"unknown {field_name}: {value}, choose from {allowed}")
    return value

def find_problems(row):
    problems = []
    checks = [
        (validate_id, [row["id"]]),
        (validate_date, [row["date"]]),
        (validate_choice, [row["kind"], KINDS, "kind"]),
        (validate_choice, [row["category"], CATEGORIES, "category"]),
        (validate_amount, [row["amount"]]),
        (validate_choice, [row["currency"], CURRENCIES, "currency"]),
    ]
    for check, args in checks:
        try:
            check(*args)
        except ValueError as e:
            problems.append(str(e))
    return problems

def validate_row(row):
    return Transaction(
        validate_id(row["id"]),
        validate_date(row["date"]),
        validate_choice(row["kind"], KINDS, "kind"),
        validate_choice(row["category"], CATEGORIES, "category"),
        validate_amount(row["amount"]),
        validate_choice(row["currency"], CURRENCIES, "currency"),
    )