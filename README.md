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
git clone https://github.com/tejavasavialugu13/SnapSpend.git
```

### 2. Navigate to the Project

```bash
cd SnapSpend
```

### 3. Create a Virtual Environment

```bash
python3 -m venv .venv
```

### 4. Activate the Virtual Environment

```bash
source .venv/bin/activate
```

### 5. Install Dependencies

```bash
pip install streamlit pandas plotly pillow
```

### 6. Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal to access SnapSpend.

## OCR Requirements

SnapSpend integrates Apple's Vision framework through a Swift helper for receipt text recognition.

The OCR functionality requires:
- macOS
- Swift
- Apple's Vision framework

## Application Goals

SnapSpend aims to make personal expense management easier by reducing manual data entry, organizing financial records, and presenting spending information in an understandable format.

## Future Improvements

- Advanced financial analytics
- Monthly and yearly spending reports
- Improved receipt recognition
- Additional export formats
- Enhanced financial insights

## Author

**Teja Vasavi Alugu**

GitHub: [@tejavasavialugu13](https://github.com/tejavasavialugu13)

## Repository

[View SnapSpend on GitHub](https://github.com/tejavasavialugu13/SnapSpend)

---

*SnapSpend – Scan Smart. Track Better. Spend Wisely.*
