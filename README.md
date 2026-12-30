# SnapSpend – Smart Expense Scanner & Personal Finance Tracker

SnapSpend is a Python-based personal finance application that helps users track expenses, scan receipts, organize spending records, and understand their financial habits through an interactive dashboard.

It combines Optical Character Recognition (OCR), receipt parsing, SQLite database management, and data visualization to simplify expense tracking.

## Features

- **Receipt Scanning:** Extract text from receipt images using OCR.
- **Automatic Receipt Parsing:** Identify relevant expense information from extracted receipt text.
- **Expense Management:** Store and manage expenses using SQLite.
- **Duplicate Detection:** Detect duplicate expense entries.
- **Expense Dashboard:** View spending information through interactive charts.
- **Expense History:** Review previously recorded transactions.
- **Budget Tracking:** Monitor spending against budgets.
- **Spending Insights:** Understand expense patterns.
- **CSV Export:** Export expense records for further analysis.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application |
| Streamlit | User interface |
| SQLite | Database |
| Pandas | Data processing |
| Plotly | Interactive visualizations |
| Apple Vision | Receipt text recognition |
| Swift | OCR integration |

## Project Structure

```text
SnapSpend/
│
├── app.py
├── database.py
├── ocr_engine.py
├── receipt_parser.py
├── vision_ocr.swift
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git
