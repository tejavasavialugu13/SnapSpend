
import sqlite3
from pathlib import Path


DB_PATH = Path(__file__).parent / "snapspend.db"


class DuplicateExpenseError(Exception):
    """Raised when an identical receipt already exists."""
    pass


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def normalize_merchant(name):
    """Normalize merchant names for duplicate comparison."""
    return " ".join(str(name).strip().lower().split())


def normalize_receipt_number(number):
    """Normalize receipt numbers while preserving leading zeros."""
    return str(number or "").strip().casefold()


def initialize_database():
    """Create tables and safely migrate existing databases."""

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                merchant TEXT NOT NULL,
                expense_date TEXT,
                total REAL NOT NULL,
                category TEXT DEFAULT 'Other',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS expense_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expense_id INTEGER NOT NULL,
                item_name TEXT NOT NULL,
                price REAL NOT NULL,
                FOREIGN KEY (expense_id)
                    REFERENCES expenses(id)
                    ON DELETE CASCADE
            )
        """)

        # Safely add receipt_number if it does not exist.
        columns = connection.execute(
            "PRAGMA table_info(expenses)"
        ).fetchall()

        column_names = [column[1] for column in columns]

        if "receipt_number" not in column_names:
            connection.execute("""
                ALTER TABLE expenses
                ADD COLUMN receipt_number TEXT
            """)

        # Create monthly budgets table.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                budget_month TEXT NOT NULL UNIQUE,
                amount REAL NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def _find_duplicate_in_connection(
    connection,
    merchant,
    expense_date,
    total,
    receipt_number=None,
    tolerance=0.01
):
    normalized_name = normalize_merchant(merchant)
    normalized_number = normalize_receipt_number(receipt_number)

    # First check receipt number.
    if normalized_number:

        candidates = connection.execute("""
            SELECT id, merchant, expense_date, total,
                   category, receipt_number
            FROM expenses
            WHERE receipt_number IS NOT NULL
            ORDER BY id DESC
        """).fetchall()

        for expense in candidates:

            if (
                normalize_merchant(expense[1]) == normalized_name
                and normalize_receipt_number(expense[5])
                == normalized_number
            ):
                return expense[:5]

        # Fallback for old records without receipt numbers.
        candidates = connection.execute("""
            SELECT id, merchant, expense_date, total, category
            FROM expenses
            WHERE receipt_number IS NULL
              AND expense_date = ?
              AND total BETWEEN ? AND ?
            ORDER BY id DESC
        """, (
            expense_date,
            float(total) - tolerance,
            float(total) + tolerance
        )).fetchall()

        for expense in candidates:
            if normalize_merchant(expense[1]) == normalized_name:
                return expense

        return None

    # Original duplicate detection when no receipt number exists.
    candidates = connection.execute("""
        SELECT id, merchant, expense_date, total, category
        FROM expenses
        WHERE expense_date = ?
          AND total BETWEEN ? AND ?
        ORDER BY id DESC
    """, (
        expense_date,
        float(total) - tolerance,
        float(total) + tolerance
    )).fetchall()

    for expense in candidates:
        if normalize_merchant(expense[1]) == normalized_name:
            return expense

    return None


def find_duplicate_expense(
    merchant,
    expense_date,
    total,
    tolerance=0.01,
    receipt_number=None
):
    """Find duplicate using receipt number or legacy fallback."""

    with get_connection() as connection:
        return _find_duplicate_in_connection(
            connection,
            merchant,
            expense_date,
            total,
            receipt_number,
            tolerance
        )


def save_expense(receipt):
    """Save a receipt after checking for duplicates."""

    merchant = receipt["merchant"]
    expense_date = receipt["date"]
    total = float(receipt["total"])
    receipt_number = receipt.get("receipt_number") or None

    with get_connection() as connection:

        duplicate = _find_duplicate_in_connection(
            connection,
            merchant,
            expense_date,
            total,
            receipt_number
        )

        if duplicate:
            raise DuplicateExpenseError(
                f"This receipt already exists. "
                f"Existing expense ID: {duplicate[0]}"
            )

        cursor = connection.execute("""
            INSERT INTO expenses (
                merchant,
                expense_date,
                total,
                category,
                receipt_number
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            merchant,
            expense_date,
            total,
            receipt.get("category", "Other"),
            receipt_number
        ))

        expense_id = cursor.lastrowid

        for item in receipt["items"]:

            connection.execute("""
                INSERT INTO expense_items (
                    expense_id,
                    item_name,
                    price
                )
                VALUES (?, ?, ?)
            """, (
                expense_id,
                item["name"],
                item["price"]
            ))

        return expense_id


def get_all_expenses():
    """Return all saved expenses."""

    with get_connection() as connection:

        cursor = connection.execute("""
            SELECT id, merchant, expense_date, total, category
            FROM expenses
            ORDER BY expense_date DESC, id DESC
        """)

        return cursor.fetchall()


def set_monthly_budget(month, amount):
    """Create or update a budget for a specific month."""

    amount = float(amount)

    if amount <= 0:
        raise ValueError("Budget must be greater than zero.")

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO budgets (budget_month, amount)
            VALUES (?, ?)
            ON CONFLICT(budget_month)
            DO UPDATE SET
                amount = excluded.amount,
                updated_at = CURRENT_TIMESTAMP
        """, (month, amount))


def get_monthly_budget(month):
    """Get the budget for a specific month."""

    with get_connection() as connection:

        result = connection.execute("""
            SELECT amount
            FROM budgets
            WHERE budget_month = ?
        """, (month,)).fetchone()

    return float(result[0]) if result else None


if __name__ == "__main__":

    initialize_database()

    print("SnapSpend database initialized.")
    print("Existing expenses:")

    for expense in get_all_expenses():
        print(expense)

    print("\nBudget storage is ready.")
