import pandas as pd
from budget_manager.validation import validate_row, find_problems
from budget_manager.storage import CSV_COLUMNS
from pathlib import Path

def load_csv(path):
    path = Path(path)
    if not path.exists():
        raise ValueError(f"File not found: {path}")
    try:
        df = pd.read_csv(path,dtype=str,keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise ValueError(f"{path} is empty")
    missing = [column for column in CSV_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Missing columns in {path}: {missing}")
    if df.empty:
        raise ValueError(f"{path} has no transactions.")
    return df

def identify_invalid(df):
    duplicated_ids = df.loc[df["id"].duplicated(keep=False), "id"].tolist()
    valid = []
    invalid = []
    for r, row in enumerate(df.to_dict("records"), start=2):
        problems = find_problems(row)
        if row["id"] in duplicated_ids:
            problems.append("duplicate id")
        if problems:
            invalid.append({"row": r, "id": row["id"], "Why": " | ".join(problems)})
        else:
            valid.append(validate_row(row).to_dict())
    return pd.DataFrame(valid,columns=CSV_COLUMNS), pd.DataFrame(invalid,columns=["row", "id", "Why"])

def money_columns(valid):
    data = valid.copy()
    data["income"] = (data["kind"] == "income").astype(int)*data["amount"]
    data["expense"] = (data["kind"] == "expense").astype(int)*data["amount"]
    return data

def overview_1(valid):
    data = money_columns(valid)
    overview = data.groupby("currency", as_index=False).agg(
        transactions=("id", "count"),
        total_income=("income", "sum"),
        total_expenses=("expense", "sum")
    )
    overview["balance"] = overview["total_income"] - overview["total_expenses"]
    return overview

def monthly_2(valid):
    data = money_columns(valid)
    data["month"] = pd.to_datetime(data["date"], format="%Y-%m-%d").dt.to_period("M").astype(str)
    monthly_overview = data.groupby(["currency", "month"], as_index=False).agg(
        total_income=("income", "sum"),
        total_expense=("expense", "sum")
    )
    monthly_overview["balance"] = monthly_overview["total_income"] - monthly_overview["total_expense"]
    return monthly_overview

def expense_ranking_3(valid):
    expenses = valid.loc[valid["kind"] == "expense"]
    ranking = expenses.groupby(["currency", "category"], as_index=False).agg(
        total_spent=("amount", "sum")
    ).sort_values(by=["currency", "total_spent"], ascending=[True,False])
    return ranking

def category_percentages_4(valid):
    ranking = expense_ranking_3(valid)
    category_pct = ranking.copy()
    spent = category_pct.groupby("currency")["total_spent"]
    category_pct["total_expenses_currency"] = spent.transform("sum")
    category_pct["share_percentage"] = category_pct["total_spent"] / category_pct["total_expenses_currency"] * 100
    return category_pct

def filtered_view_5(valid, month=None, category=None):
    filtered = valid.copy()
    if month != None:
        months = pd.to_datetime(filtered["date"], format="%Y-%m-%d").dt.to_period("M").astype(str)
        filtered = filtered.loc[months == month]
    if category != None:
        filtered = filtered.loc[filtered["category"] == category]
    return filtered

def export_views(valid, output_folder, original_path):
    output_folder= Path(output_folder)
    output_folder.mkdir(exist_ok=True)
    monthly_path = output_folder / "monthly_summary.csv"
    ranking_path = output_folder / "category_ranking.csv"
    if monthly_path == Path(original_path):
        raise ValueError(f"Export to {monthly_path} must not overwrite the original transaction file.")
    if ranking_path == Path(original_path):
        raise ValueError(f"Export to {ranking_path} must not overwrite the original transaction file.")
    monthly_2(valid).round(2).to_csv(monthly_path, index=False)
    category_percentages_4(valid).round(2).to_csv(ranking_path,index=False)
    return monthly_path, ranking_path