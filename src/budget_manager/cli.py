import argparse
import sys
from pathlib import Path
from budget_manager import services, storage, analysis
from budget_manager.validation import validate_row

DATA_FILE = Path("transactions.json")

def load_valid(csv_file):
    try:
        df = analysis.load_csv(csv_file)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
    valid, invalid = analysis.identify_invalid(df)
    print(f"Valid rows: {len(valid)}, invalid rows: {len(invalid)}")
    if not invalid.empty:
        print("Invalid rows (not used in the analysis, the file is not changed):")
        for row in invalid.to_dict("records"):
            print(f"  Row {row['row']} ({row['id']}): {row['Why']}")
    if valid.empty:
        print("There are no valid transactions in this file.", file=sys.stderr)
        sys.exit(1)
    return valid

def main():
    parser = argparse.ArgumentParser(description="Personal Budget Manager")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add")
    add.add_argument("id")
    add.add_argument("date")
    add.add_argument("kind")
    add.add_argument("category")
    add.add_argument("amount")
    add.add_argument("--currency", default="EUR")

    list_command = commands.add_parser("list")
    list_command.add_argument("--category")

    commands.add_parser("summary")

    import_command = commands.add_parser("import")
    import_command.add_argument("csv_file")

    backup = commands.add_parser("backup")
    backup.add_argument("destination")

    analyse_command = commands.add_parser("analyse")
    analyse_command.add_argument("csv_file")
    filter_command = commands.add_parser("filter")
    filter_command.add_argument("csv_file")
    filter_command.add_argument("--month")
    filter_command.add_argument("--category")
    export_command = commands.add_parser("export")
    export_command.add_argument("csv_file")
    export_command.add_argument("--out", default="reports")

    args = parser.parse_args()
    try:
        transactions = storage.load_transactions(DATA_FILE)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)

    if args.command == "add":
        row = {
            "id": args.id,
            "date": args.date,
            "kind": args.kind,
            "category": args.category,
            "amount": args.amount,
            "currency": args.currency,
        }
        try:
            new_transaction = validate_row(row)
            services.add_transaction(transactions, new_transaction)
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            sys.exit(1)
        storage.save_transactions(DATA_FILE, transactions)
        print(f"Transaction {new_transaction.id} was added.")
    elif args.command == "list":
        if args.category is not None:
            transactions = services.filter_by_category(transactions, args.category)
        for t in transactions:
            print(f"{t.id} {t.date} {t.kind} {t.category} {t.amount} {t.currency}")

    elif args.command == "summary":
        summary = services.summarize(transactions)
        print(f"Income: {round(summary['Income'], 2)}")
        print(f"Expenses: {round(summary['Expenses'], 2)}")
        print(f"Balance: {round(summary['Balance'], 2)}")
        for category, total in services.totals_by_category(transactions).items():
            print(f"{category}: {total}")
    elif args.command == "import":
        new_transactions, errors = storage.import_csv(args.csv_file)
        added = 0
        for t in new_transactions:
            try:
                services.add_transaction(transactions, t)
                added += 1
            except ValueError as error:
                errors.append(str(error))
        storage.save_transactions(DATA_FILE, transactions)
        print(f"Imported {added} transactions")
        for message in errors:
            print(message, file=sys.stderr)
    elif args.command == "backup":
        if Path(args.destination).exists():
            print(f"error: {args.destination} already exists", file=sys.stderr)
            sys.exit(1)
        storage.save_transactions(args.destination, transactions)
        print(f"Backup saved to {args.destination}")
    elif args.command == "analyse":
        valid= load_valid(args.csv_file)
        print("\n== Overview per currency ==")
        print(analysis.overview_1(valid))
        print("\n== Monthly summary ==")
        print(analysis.monthly_2(valid))
        percentages = analysis.category_percentages_4(valid)
        print("\n== Expense ranking (share = category expenses / total expenses in that currency) ==")
        if percentages.empty:
            print("Category percentage: N/A (total expenses are 0)")
        else:
            print(percentages)
    elif args.command == "filter":
        valid = load_valid(args.csv_file)
        filtered = analysis.filtered_view_5(valid, args.month, args.category)
        if filtered.empty:
            print("No matching transactions")
        else:
            print(filtered)
    elif args.command == "export":
        valid = load_valid(args.csv_file)
        try:
            monthly_path, ranking_path = analysis.export_views(valid, args.out, args.csv_file)
        except ValueError as error:
            print(f"error: {error}", file=sys.stderr)
            sys.exit(1)
        print(f"Monthly summary was saved in {monthly_path}")
        print(f"Category ranking was saved in {ranking_path}")


if __name__ == "__main__":
    main()