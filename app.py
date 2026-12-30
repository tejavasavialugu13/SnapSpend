import streamlit as st
import pandas as pd
import plotly.express as px

from pathlib import Path
from datetime import date
import tempfile

from ocr_engine import extract_text
from receipt_parser import parse_receipt

from database import (
    initialize_database,
    save_expense,
    get_all_expenses,
    find_duplicate_expense,
    DuplicateExpenseError,
    get_connection,
    set_monthly_budget,
    get_monthly_budget
)


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="SnapSpend | Smart Expense Tracker",
    page_icon="S",
    layout="wide",
    initial_sidebar_state="expanded"
)

initialize_database()

# SnapSpend uses one permanent white theme.
IS_LIGHT = True


# =========================================================
# CATEGORY BUDGET DATABASE
# =========================================================

def initialize_category_budgets():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS category_budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                budget_month TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(budget_month, category)
            )
        """)


def set_category_budget(month, category, amount):
    amount = float(amount)

    if amount <= 0:
        raise ValueError("Budget must be greater than zero.")

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO category_budgets (
                budget_month, category, amount
            )
            VALUES (?, ?, ?)
            ON CONFLICT(budget_month, category)
            DO UPDATE SET
                amount = excluded.amount,
                updated_at = CURRENT_TIMESTAMP
        """, (month, category, amount))


def get_category_budgets(month):
    with get_connection() as connection:
        result = connection.execute("""
            SELECT category, amount
            FROM category_budgets
            WHERE budget_month = ?
        """, (month,)).fetchall()

    return {
        category: float(amount)
        for category, amount in result
    }


initialize_category_budgets()


# =========================================================
# PERMANENT WHITE THEME
# =========================================================

st.markdown("""
<style>
:root {
    color-scheme: light !important;
}

html, body, #root,
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
[data-testid="stHeader"],
[data-testid="stBottom"],
.block-container {
    background: #FFFFFF !important;
    color: #202820 !important;
    font-family: -apple-system, BlinkMacSystemFont,
                 "SF Pro Display", "Segoe UI", sans-serif;
}

.block-container {
    max-width: 1500px;
    padding: 2rem 3rem 3rem 3rem;
}

[data-testid="stHeader"],
[data-testid="stToolbar"] {
    background: #FFFFFF !important;
}

/* General text */
.stApp p,
.stApp label,
.stApp li,
.stApp span,
.stApp small,
.stApp .stMarkdown,
[data-testid="stMarkdownContainer"],
[data-testid="stWidgetLabel"],
[data-testid="stCaptionContainer"] {
    color: #202820 !important;
}

h1, h2, h3, h4, h5, h6 {
    color: #202820 !important;
    font-weight: 650 !important;
    letter-spacing: -0.5px;
}

h1 { font-size: 2.35rem !important; }
h2 { font-size: 1.65rem !important; }
h3 { font-size: 1.2rem !important; }

small { color: #667166 !important; }

/* Replace the app's old inline dark card backgrounds */
.stApp [style*="background:#202A23"],
.stApp [style*="background: #202A23"],
.stApp [style*="background-color:#202A23"],
.stApp [style*="background-color: #202A23"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border-color: #DDE3DD !important;
}

/* Sidebar */
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div,
[data-testid="stSidebar"] > div:first-child,
[data-testid="stSidebarContent"],
[data-testid="stSidebarUserContent"] {
    background: #F7F9F7 !important;
    color: #202820 !important;
    border-color: #DDE3DD !important;
}

[data-testid="stSidebarContent"] {
    padding: 1.5rem 1rem !important;
}

[data-testid="stSidebar"] * {
    color: #202820 !important;
}

[data-testid="stSidebar"] hr {
    border-color: #DDE3DD !important;
}

[data-testid="stSidebar"] div[data-testid="stButton"] {
    width: 100% !important;
    margin-bottom: 8px !important;
}

[data-testid="stSidebar"] div[data-testid="stButton"] button {
    width: 100% !important;
    min-height: 48px !important;
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    background: #FFFFFF !important;
    color: #202820 !important;
    -webkit-text-fill-color: #202820 !important;
    border: 1px solid #D5DDD5 !important;
    border-radius: 11px !important;
    padding: 10px 15px !important;
    font-size: 0.93rem !important;
    font-weight: 650 !important;
    box-shadow: none !important;
}

[data-testid="stSidebar"] div[data-testid="stButton"] button * {
    color: #202820 !important;
    -webkit-text-fill-color: #202820 !important;
}

[data-testid="stSidebar"] div[data-testid="stButton"] button:hover {
    background: #EDF2ED !important;
    border-color: #AAB8AA !important;
}

[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="primary"] {
    background: #202820 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 1px solid #202820 !important;
}

[data-testid="stSidebar"] div[data-testid="stButton"] button[kind="primary"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Header and section labels */
.snap-brand {
    font-size: 2.2rem;
    font-weight: 750;
    letter-spacing: -1.5px;
    color: #202820 !important;
    margin-bottom: 0;
}

.snap-brand span { color: #3C7650 !important; }

.snap-subtitle {
    color: #667166 !important;
    font-size: 0.95rem;
    margin-top: 0.15rem;
}

.snap-date {
    color: #667166 !important;
    font-size: 0.85rem;
    text-align: right;
    padding-top: 0.65rem;
}

.section-kicker {
    color: #3C7650 !important;
    font-size: 0.72rem;
    font-weight: 750;
    letter-spacing: 1.7px;
    text-transform: uppercase;
    margin-bottom: 0.35rem;
}

.section-description {
    color: #667166 !important;
    font-size: 0.92rem;
    margin-top: -0.4rem;
    margin-bottom: 1.2rem;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #DDE3DD !important;
    border-radius: 17px !important;
    padding: 1.25rem 1.3rem !important;
    box-shadow: none !important;
}

div[data-testid="stMetric"]:hover {
    border-color: #BBC8BB !important;
    box-shadow: none !important;
    transform: translateY(-1px);
}

div[data-testid="stMetricLabel"],
div[data-testid="stMetricLabel"] p,
div[data-testid="stMetricValue"],
div[data-testid="stMetricValue"] div,
div[data-testid="stMetricDelta"] {
    color: #202820 !important;
}

/* Buttons */
div.stButton > button,
div.stDownloadButton > button,
div.stFormSubmitButton > button {
    border-radius: 11px !important;
    min-height: 43px !important;
    padding: 0.5rem 1.2rem !important;
    font-weight: 650 !important;
    border: 1px solid #202820 !important;
    background: #202820 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    box-shadow: none !important;
}

div.stButton > button *,
div.stDownloadButton > button *,
div.stFormSubmitButton > button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

div.stButton > button:hover,
div.stDownloadButton > button:hover,
div.stFormSubmitButton > button:hover {
    background: #3B463B !important;
    border-color: #3B463B !important;
}

/* Inputs */
.stTextInput input,
.stNumberInput input,
.stDateInput input,
.stTextArea textarea,
input,
textarea {
    background: #FFFFFF !important;
    color: #202820 !important;
    -webkit-text-fill-color: #202820 !important;
    border: 1px solid #CDD6CD !important;
    border-radius: 10px !important;
    box-shadow: none !important;
}

input::placeholder,
textarea::placeholder {
    color: #778177 !important;
    -webkit-text-fill-color: #778177 !important;
}

input:focus,
textarea:focus {
    border-color: #667D66 !important;
    box-shadow: 0 0 0 1px #667D66 !important;
}

[data-baseweb="input"],
[data-baseweb="input"] > div,
[data-baseweb="textarea"],
[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    color: #202820 !important;
    border-color: #CDD6CD !important;
}

[data-baseweb="select"] *,
[data-baseweb="input"] *,
[data-baseweb="textarea"] * {
    color: #202820 !important;
}

/* Dropdown menus */
[data-baseweb="popover"],
[data-baseweb="menu"],
[data-baseweb="list"],
[data-baseweb="option"] {
    background: #FFFFFF !important;
    color: #202820 !important;
}

[data-baseweb="option"] * {
    color: #202820 !important;
}

[data-baseweb="option"]:hover {
    background: #EDF2ED !important;
}

[data-testid="stCheckbox"],
[data-testid="stRadio"],
[data-testid="stToggle"],
[data-testid="stCheckbox"] label,
[data-testid="stRadio"] label,
[data-testid="stToggle"] label {
    color: #202820 !important;
}

/* Containers, forms and expanders */
div[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stForm"],
[data-testid="stExpander"],
[data-testid="stExpander"] details,
[data-testid="stExpander"] summary {
    background: #FFFFFF !important;
    color: #202820 !important;
    border: 1px solid #DDE3DD !important;
    border-radius: 14px !important;
    box-shadow: none !important;
}

[data-testid="stVerticalBlockBorderWrapper"] *,
[data-testid="stForm"] *,
[data-testid="stExpander"] summary * {
    color: #202820 !important;
}

/* Tables */
[data-testid="stDataFrame"],
[data-testid="stTable"],
[data-testid="stTable"] table {
    background: #FFFFFF !important;
    color: #202820 !important;
    border: 1px solid #DDE3DD !important;
    border-radius: 13px !important;
}

[data-testid="stTable"] th,
[data-testid="stTable"] td,
[data-testid="stTable"] tr {
    background: #FFFFFF !important;
    color: #202820 !important;
    border-color: #DDE3DD !important;
}

/* Progress bars */
[data-testid="stProgress"],
[data-testid="stProgressBar"] {
    background: #E8EEE8 !important;
    border: 1px solid #DDE3DD !important;
    border-radius: 20px !important;
}

[data-testid="stProgress"] > div,
[data-testid="stProgressBar"] > div {
    background: #E8EEE8 !important;
}

[data-testid="stProgress"] > div > div,
[data-testid="stProgressBar"] > div > div {
    background: #202820 !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: #FFFFFF !important;
    color: #202820 !important;
    border: 1px dashed #BBC8BB !important;
    border-radius: 15px !important;
    padding: 1rem !important;
}

[data-testid="stFileUploader"] section {
    background: #FFFFFF !important;
    color: #202820 !important;
}

[data-testid="stFileUploader"] * {
    color: #202820 !important;
}

[data-testid="stFileUploader"] button {
    background: #202820 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: 1px solid #202820 !important;
}

[data-testid="stFileUploader"] button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Alerts and charts */
[data-testid="stAlert"] {
    background: #FFFFFF !important;
    color: #202820 !important;
    border-color: #DDE3DD !important;
    border-radius: 12px !important;
}

[data-testid="stAlert"] * {
    color: #202820 !important;
}

[data-testid="stPlotlyChart"] {
    background: #FFFFFF !important;
}

/* Dividers and footer */
hr {
    border-color: #DDE3DD !important;
    margin-top: 1.5rem;
    margin-bottom: 1.5rem;
}

.snap-footer {
    text-align: center;
    color: #667166 !important;
    font-size: 0.8rem;
    padding: 1rem 0;
    letter-spacing: 0.2px;
}

footer { visibility: hidden; }

[data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"] {
    background-color: transparent !important;
}

/* Responsive layout */
@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
        padding-top: 1rem;
    }

    h1 { font-size: 1.8rem !important; }

    div[data-testid="stMetric"] {
        padding: 1rem !important;
    }
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# REUSABLE UI HELPERS
# =========================================================

def section_heading(kicker, title, description=None):
    st.markdown(
        f"""
        <div class="section-kicker">{kicker}</div>
        <h2 style="margin-top:0;">{title}</h2>
        """,
        unsafe_allow_html=True
    )

    if description:
        st.markdown(
            f'<div class="section-description">{description}</div>',
            unsafe_allow_html=True
        )


def currency(value):
    return f"₹{float(value):,.2f}"


def configure_chart(fig, height=340):
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="-apple-system, BlinkMacSystemFont, sans-serif",
            color="#202820",
            size=12
        ),
        title_font=dict(size=15, color="#202820"),
        margin=dict(l=15, r=15, t=55, b=20),
        legend=dict(
            bgcolor="rgba(255,255,255,0)",
            font=dict(color="#202820")
        )
    )

    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor="#202820",
        tickfont=dict(color="#202820")
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#E1E6E1",
        zeroline=False,
        tickfont=dict(color="#202820")
    )

    return fig


# =========================================================
# HEADER
# =========================================================

header_left, header_right = st.columns([3, 1])

with header_left:
    st.markdown(
        """
        <div class="snap-brand">Snap<span>Spend</span></div>
        <div class="snap-subtitle">
            Smart Expense Scanner & Personal Finance Tracker
        </div>
        """,
        unsafe_allow_html=True
    )

with header_right:
    st.markdown(
        f"""
        <div class="snap-date">
            {date.today().strftime("%A, %d %B %Y")}
        </div>
        """,
        unsafe_allow_html=True
    )

st.divider()


# =========================================================
# CUSTOM SIDEBAR NAVIGATION
# =========================================================

PAGES = [
    "Dashboard",
    "Scan Receipt",
    "Expense History",
    "Smart Insights",
    "Budget Management"
]

if "page" not in st.session_state:
    st.session_state["page"] = "Dashboard"


with st.sidebar:
    st.markdown(
        """
        <div style="padding:0.4rem 0.4rem 1.3rem 0.4rem;">
            <div style="
                font-size:1.55rem;
                font-weight:750;
                letter-spacing:-1px;
                color:#202820;
            ">
                S<span style="color:#3C7650;">.</span>
            </div>
            <div style="
                color:#667166;
                font-size:0.75rem;
                letter-spacing:1.5px;
                font-weight:650;
            ">
                PERSONAL FINANCE
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("**WORKSPACE**")

    for page_name in PAGES:
        is_selected = st.session_state["page"] == page_name

        if st.button(
            page_name,
            key=f"nav_{page_name.lower().replace(' ', '_')}",
            type="primary" if is_selected else "secondary",
            use_container_width=True
        ):
            st.session_state["page"] = page_name
            st.rerun()

    st.divider()

    st.markdown(
        """
        <div style="
            background:#FFFFFF;
            border:1px solid #DDE3DD;
            border-radius:12px;
            padding:13px;
        ">
            <div style="
                color:#3C7650;
                font-size:0.72rem;
                font-weight:750;
                letter-spacing:1px;
            ">
                SNAPSPEND
            </div>
            <div style="
                color:#667166;
                font-size:0.78rem;
                margin-top:5px;
            ">
                Your money. Your clarity.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


page = st.session_state["page"]


# =========================================================
# LOAD EXPENSES
# =========================================================

def load_expenses():
    records = get_all_expenses()

    columns = [
        "id",
        "merchant",
        "date",
        "total",
        "category"
    ]

    df = pd.DataFrame(records, columns=columns)

    if not df.empty:
        df["total"] = pd.to_numeric(
            df["total"],
            errors="coerce"
        )

        df["date"] = pd.to_datetime(
            df["date"],
            errors="coerce"
        )

        df["category"] = (
            df["category"]
            .fillna("Other")
            .replace("", "Other")
        )

        df["merchant"] = (
            df["merchant"]
            .fillna("Unknown Merchant")
        )

    return df


# =========================================================
# DASHBOARD
# =========================================================

if page == "Dashboard":
    section_heading(
        "OVERVIEW",
        "Your Spending Overview",
        "A clear picture of your finances, all in one place."
    )

    df = load_expenses()
    current_month = date.today().strftime("%Y-%m")

    if not df.empty:
        month_df = df[
            df["date"].dt.strftime("%Y-%m") == current_month
        ].copy()
    else:
        month_df = pd.DataFrame(
            columns=["id", "merchant", "date", "total", "category"]
        )

    monthly_spending = float(month_df["total"].sum())

    section_heading("MONTHLY SUMMARY", "Budget Snapshot")
    monthly_budget = get_monthly_budget(current_month)

    if monthly_budget is not None:
        monthly_remaining = monthly_budget - monthly_spending
        monthly_usage = monthly_spending / monthly_budget * 100

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Monthly Budget", currency(monthly_budget))
        col2.metric("Spent This Month", currency(monthly_spending))
        col3.metric("Remaining Budget", currency(monthly_remaining))
        col4.metric("Budget Used", f"{monthly_usage:.1f}%")

        st.progress(min(monthly_usage / 100, 1.0))

        if monthly_spending > monthly_budget:
            st.error(
                f"Monthly budget exceeded by "
                f"{currency(abs(monthly_remaining))}."
            )
        elif monthly_usage >= 80:
            st.warning(
                f"You have used {monthly_usage:.1f}% "
                "of your monthly budget. Watch your spending."
            )
        else:
            st.success(
                f"You have used {monthly_usage:.1f}% "
                "of your monthly budget."
            )
    else:
        col1, col2 = st.columns(2)
        col1.metric("Spent This Month", currency(monthly_spending))
        col2.metric("Monthly Budget", "Not set")

        st.info(
            "Set your monthly budget in Budget Management "
            "to monitor your remaining balance."
        )

    st.divider()

    section_heading("CATEGORY TRACKING", "Category Budget Overview")
    dashboard_category_budgets = get_category_budgets(current_month)

    if not dashboard_category_budgets:
        st.info(
            "No category budgets set. "
            "Configure them in Budget Management."
        )
    else:
        for category_name, category_limit in dashboard_category_budgets.items():
            category_spending = float(
                month_df.loc[
                    month_df["category"] == category_name,
                    "total"
                ].sum()
            )

            category_remaining = category_limit - category_spending
            category_usage = category_spending / category_limit * 100

            with st.container(border=True):
                st.markdown(f"**{category_name}**")

                col1, col2, col3 = st.columns(3)
                col1.metric("Budget", currency(category_limit))
                col2.metric("Spent", currency(category_spending))
                col3.metric("Remaining", currency(category_remaining))

                st.progress(min(category_usage / 100, 1.0))

                if category_spending > category_limit:
                    st.error(
                        f"Budget exceeded by "
                        f"{currency(abs(category_remaining))}."
                    )
                elif category_usage >= 80:
                    st.warning(
                        f"{category_usage:.1f}% of this budget used."
                    )
                else:
                    st.success(
                        f"{category_usage:.1f}% of this budget used."
                    )

    st.divider()

    section_heading("YOUR FINANCES", "Overall Spending Statistics")

    if df.empty:
        st.info(
            "No expenses yet. Scan your first receipt to get started."
        )
    else:
        total_spending = df["total"].sum()
        receipt_count = len(df)
        average_spending = total_spending / receipt_count

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Spending", currency(total_spending))
        col2.metric("Total Receipts", receipt_count)
        col3.metric("Average Receipt", currency(average_spending))

        st.divider()

        left, right = st.columns(2)

        with left:
            st.subheader("Spending by Merchant")

            merchant_data = (
                df.groupby("merchant", as_index=False)["total"]
                .sum()
                .sort_values("total", ascending=False)
            )

            fig = px.bar(
                merchant_data,
                x="merchant",
                y="total",
                title="Merchant-wise Expenses",
                color_discrete_sequence=["#202820"]
            )

            fig = configure_chart(fig)
            st.plotly_chart(fig, width="stretch")

        with right:
            st.subheader("Expense Categories")

            category_data = (
                df.groupby("category", as_index=False)["total"]
                .sum()
            )

            pie_colors = [
                "#202820", "#444444", "#777777", "#AAAAAA",
                "#CCCCCC", "#E0E0E0", "#555555"
            ]

            fig = px.pie(
                category_data,
                names="category",
                values="total",
                hole=0.62,
                color_discrete_sequence=pie_colors
            )

            fig.update_traces(
                textposition="inside",
                textinfo="percent"
            )

            fig = configure_chart(fig)
            st.plotly_chart(fig, width="stretch")

        st.divider()
        st.subheader("Recent Expenses")

        recent_df = df.sort_values(
            "date",
            ascending=False
        ).copy()

        st.dataframe(
            recent_df,
            width="stretch",
            hide_index=True
        )


# =========================================================
# SCAN RECEIPT
# =========================================================

elif page == "Scan Receipt":
    if st.session_state.get("save_success"):
        st.success(st.session_state.pop("save_success"))

    section_heading(
        "SMART SCANNER",
        "Scan Your Receipt",
        "Upload a receipt and let Apple Vision extract the details."
    )

    with st.container(border=True):
        st.markdown("**Upload Receipt Image**")

        uploaded_file = st.file_uploader(
            "Choose a receipt image",
            type=["png", "jpg", "jpeg"],
            key="receipt_uploader"
        )

        if uploaded_file is not None:
            st.image(
                uploaded_file,
                caption="Uploaded Receipt",
                width=350
            )

            if st.button(
                "SCAN RECEIPT",
                type="primary",
                use_container_width=True
            ):
                try:
                    with tempfile.NamedTemporaryFile(
                        suffix=Path(uploaded_file.name).suffix,
                        delete=False
                    ) as temp_file:
                        temp_file.write(uploaded_file.getvalue())
                        temp_path = Path(temp_file.name)

                    try:
                        with st.spinner(
                            "Reading receipt with Apple Vision..."
                        ):
                            extracted_text = extract_text(temp_path)

                        parsed = parse_receipt(extracted_text)

                        st.session_state["receipt_data"] = parsed
                        st.session_state["ocr_text"] = extracted_text

                        st.success("Receipt scanned successfully!")
                    finally:
                        temp_path.unlink(missing_ok=True)

                except Exception as error:
                    st.error(f"Scanning failed: {error}")

    if "receipt_data" in st.session_state:
        st.divider()

        section_heading(
            "REVIEW & CONFIRM",
            "Review Extracted Information",
            "Check the details before saving your expense."
        )

        receipt = st.session_state["receipt_data"]

        with st.form("receipt_review_form"):
            merchant = st.text_input(
                "Merchant Name",
                value=receipt["merchant"]
            )

            receipt_number = st.text_input(
                "Receipt Number",
                value=receipt.get("receipt_number", "")
            )

            expense_date = st.date_input(
                "Purchase Date",
                value=(
                    date.fromisoformat(receipt["date"])
                    if receipt["date"]
                    else date.today()
                )
            )

            category = st.selectbox(
                "Category",
                [
                    "Food & Groceries",
                    "Shopping",
                    "Transport",
                    "Healthcare",
                    "Entertainment",
                    "Bills",
                    "Other"
                ]
            )

            st.markdown("**Receipt Items**")
            edited_items = []

            for index, item in enumerate(receipt["items"]):
                col1, col2 = st.columns(2)

                with col1:
                    name = st.text_input(
                        f"Item {index + 1}",
                        value=item["name"],
                        key=f"item_name_{index}"
                    )

                with col2:
                    price = st.number_input(
                        f"Price {index + 1} (₹)",
                        min_value=0.0,
                        value=float(item["price"]),
                        key=f"item_price_{index}"
                    )

                edited_items.append({
                    "name": name,
                    "price": price
                })

            calculated_total = sum(
                item["price"] for item in edited_items
            )

            st.metric(
                "Calculated Item Total",
                currency(calculated_total)
            )

            receipt_total = st.number_input(
                "Receipt Total (₹)",
                min_value=0.0,
                value=float(receipt["total"]),
                step=1.0
            )

            submitted = st.form_submit_button(
                "SAVE EXPENSE",
                type="primary",
                use_container_width=True
            )

            if submitted:
                if not merchant.strip():
                    st.error("Please enter a merchant name.")

                elif not edited_items:
                    st.error(
                        "No items found. Please scan or add items."
                    )

                elif any(
                    not item["name"].strip()
                    for item in edited_items
                ):
                    st.error("Every item must have a name.")

                elif abs(calculated_total - receipt_total) > 0.01:
                    st.error(
                        "Item total and receipt total do not match. "
                        "Please correct them before saving."
                    )

                else:
                    final_receipt = {
                        "merchant": merchant.strip(),
                        "date": expense_date.isoformat(),
                        "receipt_number": receipt_number.strip(),
                        "total": receipt_total,
                        "category": category,
                        "items": edited_items
                    }

                    try:
                        duplicate = find_duplicate_expense(
                            final_receipt["merchant"],
                            final_receipt["date"],
                            final_receipt["total"],
                            receipt_number=final_receipt["receipt_number"]
                        )

                        if duplicate:
                            st.warning(
                                "Duplicate receipt detected! "
                                "This receipt has not been saved."
                            )

                            st.info(
                                f"Existing Expense ID: {duplicate[0]}\n\n"
                                f"Merchant: {duplicate[1]}\n\n"
                                f"Date: {duplicate[2]}\n\n"
                                f"Total: {currency(duplicate[3])}"
                            )
                        else:
                            expense_id = save_expense(final_receipt)

                            st.session_state["save_success"] = (
                                f"Expense saved successfully! "
                                f"ID: {expense_id}"
                            )

                            st.session_state.pop("receipt_data", None)
                            st.session_state.pop("ocr_text", None)

                            st.rerun()

                    except DuplicateExpenseError as error:
                        st.warning(str(error))

                    except Exception as error:
                        st.error(
                            f"Could not save expense: {error}"
                        )

        if st.session_state.get("ocr_text"):
            with st.expander("View Original OCR Text"):
                st.text(st.session_state["ocr_text"])


# =========================================================
# EXPENSE HISTORY
# =========================================================

elif page == "Expense History":
    section_heading(
        "TRANSACTION RECORDS",
        "Your Expense History",
        "Review your saved receipts and export your records."
    )

    df = load_expenses()

    if df.empty:
        st.info("No saved expenses yet.")
    else:
        col1, col2 = st.columns(2)
        col1.metric("Recorded Expenses", len(df))
        col2.metric("Total Recorded", currency(df["total"].sum()))

        st.divider()

        st.dataframe(
            df.sort_values("date", ascending=False),
            width="stretch",
            hide_index=True
        )

        csv_data = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="DOWNLOAD EXPENSES AS CSV",
            data=csv_data,
            file_name="snapspend_expenses.csv",
            mime="text/csv"
        )


# =========================================================
# SMART SPENDING INSIGHTS
# =========================================================

elif page == "Smart Insights":
    section_heading(
        "FINANCIAL INTELLIGENCE",
        "Smart Spending Insights",
        "Understand your spending habits and discover opportunities to save."
    )

    df = load_expenses()

    if df.empty:
        st.info(
            "No expense records available. "
            "Scan receipts to generate spending insights."
        )
    else:
        total_spending = df["total"].sum()
        average_receipt = df["total"].mean()
        highest_receipt = df.loc[df["total"].idxmax()]

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Spending", currency(total_spending))
        col2.metric("Average Receipt", currency(average_receipt))
        col3.metric("Highest Receipt", currency(highest_receipt["total"]))

        st.divider()

        section_heading(
            "01 / CATEGORY ANALYSIS",
            "Spending by Category"
        )

        category_data = (
            df.groupby("category", as_index=False)["total"]
            .sum()
            .sort_values("total", ascending=False)
        )

        category_data["percentage"] = (
            category_data["total"] / total_spending * 100
        )

        if not category_data.empty:
            top_category = category_data.iloc[0]

            col1, col2 = st.columns([1, 2])

            with col1:
                st.metric(
                    "Highest Spending Category",
                    top_category["category"]
                )

                st.metric(
                    "Amount Spent",
                    currency(top_category["total"])
                )

                st.metric(
                    "Share of Spending",
                    f"{top_category['percentage']:.1f}%"
                )

            with col2:
                pie_colors = [
                    "#202820", "#444444", "#777777", "#AAAAAA",
                    "#CCCCCC", "#E0E0E0", "#555555"
                ]

                fig = px.pie(
                    category_data,
                    names="category",
                    values="total",
                    hole=0.6,
                    color_discrete_sequence=pie_colors,
                    title="Category Spending Distribution"
                )

                fig = configure_chart(fig)
                st.plotly_chart(fig, width="stretch")

            display_categories = category_data.copy()
            display_categories["percentage"] = (
                display_categories["percentage"].map(
                    lambda value: f"{value:.1f}%"
                )
            )

            st.dataframe(
                display_categories,
                width="stretch",
                hide_index=True
            )

        st.divider()

        section_heading(
            "02 / MERCHANT ANALYSIS",
            "Top Spending Merchants"
        )

        merchant_data = (
            df.groupby("merchant", as_index=False)["total"]
            .sum()
            .sort_values("total", ascending=False)
        )

        top_merchant = merchant_data.iloc[0]

        st.metric(
            "Highest Spending Merchant",
            top_merchant["merchant"],
            help="Merchant with the highest combined receipt total."
        )

        fig = px.bar(
            merchant_data,
            x="merchant",
            y="total",
            title="Total Spending by Merchant",
            color_discrete_sequence=["#202820"],
            text_auto=".2f"
        )

        fig = configure_chart(fig)
        st.plotly_chart(fig, width="stretch")

        st.divider()

        section_heading(
            "03 / SPENDING TRENDS",
            "Monthly Spending Trend"
        )

        dated_df = df.dropna(subset=["date"]).copy()

        if not dated_df.empty:
            dated_df["month"] = (
                dated_df["date"].dt.to_period("M").astype(str)
            )

            monthly_data = (
                dated_df.groupby("month", as_index=False)["total"]
                .sum()
                .sort_values("month")
            )

            fig = px.line(
                monthly_data,
                x="month",
                y="total",
                markers=True,
                title="Monthly Expense Trend",
                color_discrete_sequence=["#202820"]
            )

            fig.update_traces(
                line=dict(width=3),
                marker=dict(size=8)
            )

            fig = configure_chart(fig)
            st.plotly_chart(fig, width="stretch")

            st.dataframe(
                monthly_data,
                width="stretch",
                hide_index=True
            )
        else:
            st.info("Valid dates are needed for monthly analysis.")

        st.divider()

        section_heading(
            "04 / DAILY ANALYSIS",
            "Daily Spending"
        )

        if not dated_df.empty:
            daily_data = (
                dated_df.groupby(
                    dated_df["date"].dt.date
                )["total"].sum()
            )

            active_days = len(daily_data)
            daily_average = (
                daily_data.mean()
                if active_days > 0
                else 0
            )

            col1, col2 = st.columns(2)

            col1.metric(
                "Average Spending per Active Day",
                currency(daily_average)
            )

            col2.metric(
                "Days with Recorded Spending",
                active_days
            )

            st.caption(
                "Active day means a calendar date on which "
                "at least one receipt was recorded."
            )
        else:
            st.info("Valid dates are needed for daily analysis.")

        st.divider()

        section_heading(
            "05 / ANOMALY DETECTION",
            "Unusually High Expenses"
        )

        median_receipt = df["total"].median()
        unusual_threshold = median_receipt * 1.5

        unusual_expenses = df[
            df["total"] > unusual_threshold
        ].copy()

        st.caption(
            "A receipt is flagged when its total is more than "
            "1.5 times the median receipt amount."
        )

        st.metric(
            "Unusual Expense Threshold",
            currency(unusual_threshold)
        )

        if unusual_expenses.empty:
            st.success(
                "No unusually high receipts were detected "
                "using this threshold."
            )
        else:
            st.warning(
                f"{len(unusual_expenses)} unusually high "
                "receipt(s) detected."
            )

            st.dataframe(
                unusual_expenses[
                    ["date", "merchant", "category", "total"]
                ].sort_values("total", ascending=False),
                width="stretch",
                hide_index=True
            )

        st.divider()

        section_heading(
            "06 / SMART RECOMMENDATIONS",
            "Saving Suggestions"
        )

        suggestions = []

        if len(df) < 3:
            suggestions.append(
                "Record a few more receipts to build a more "
                "reliable picture of your spending habits."
            )

        if not category_data.empty:
            highest_category = category_data.iloc[0]
            category_percentage = highest_category["percentage"]

            if category_percentage >= 50:
                suggestions.append(
                    f"{category_percentage:.1f}% of your recorded "
                    f"spending is in {highest_category['category']}. "
                    "Review this category for possible savings."
                )

        if not merchant_data.empty:
            merchant_percentage = (
                top_merchant["total"] / total_spending * 100
                if total_spending > 0
                else 0
            )

            if merchant_percentage >= 50:
                suggestions.append(
                    f"{merchant_percentage:.1f}% of your spending "
                    f"is recorded at {top_merchant['merchant']}. "
                    "Compare prices with alternatives where practical."
                )

        if not unusual_expenses.empty:
            suggestions.append(
                "Review the unusually high receipts to check "
                "whether they were necessary or one-time purchases."
            )

        if len(category_data) == 1:
            suggestions.append(
                "Only one spending category is currently recorded. "
                "Choose the correct category when saving future receipts "
                "to improve your insights."
            )

        if not suggestions:
            suggestions.append(
                "Keep recording your receipts regularly. "
                "More records will help reveal useful spending patterns."
            )

        for index, suggestion in enumerate(suggestions, start=1):
            with st.container(border=True):
                st.markdown(f"**{index:02d}**  {suggestion}")

        st.divider()

        st.caption(
            "Insights are based only on receipts saved in SnapSpend. "
            "They are estimates, not financial advice."
        )


# =========================================================
# BUDGET MANAGEMENT
# =========================================================

elif page == "Budget Management":
    section_heading(
        "FINANCIAL PLANNING",
        "Budget Management",
        "Set monthly and category spending limits and monitor your progress."
    )

    df = load_expenses()

    selected_month = st.date_input(
        "Select Budget Month",
        value=date.today().replace(day=1),
        help="Choose any date in the month you want to manage."
    )

    month_key = selected_month.strftime("%Y-%m")

    month_df = (
        df[
            df["date"].dt.strftime("%Y-%m") == month_key
        ].copy()
        if not df.empty
        else pd.DataFrame(
            columns=["id", "merchant", "date", "total", "category"]
        )
    )

    monthly_spending = (
        float(month_df["total"].sum())
        if not month_df.empty
        else 0.0
    )

    st.divider()

    section_heading(
        "01 / MONTHLY LIMIT",
        "Monthly Budget",
        "Define how much you plan to spend this month."
    )

    current_budget = get_monthly_budget(month_key)

    with st.form("monthly_budget_form"):
        monthly_budget_input = st.number_input(
            "Set Your Monthly Budget (₹)",
            min_value=0.0,
            value=float(current_budget or 0.0),
            step=500.0
        )

        save_monthly = st.form_submit_button(
            "SAVE MONTHLY BUDGET",
            type="primary",
            use_container_width=True
        )

        if save_monthly:
            if monthly_budget_input <= 0:
                st.error("Please enter a budget greater than zero.")
            else:
                set_monthly_budget(
                    month_key,
                    monthly_budget_input
                )

                st.success("Monthly budget saved successfully!")
                st.rerun()

    current_budget = get_monthly_budget(month_key)

    if current_budget is not None:
        remaining = current_budget - monthly_spending
        usage = monthly_spending / current_budget * 100

        col1, col2, col3 = st.columns(3)
        col1.metric("Monthly Budget", currency(current_budget))
        col2.metric("Spent This Month", currency(monthly_spending))

        col3.metric(
            "Remaining Budget",
            currency(remaining),
            delta=f"{usage:.1f}% used",
            delta_color="inverse"
        )

        st.progress(min(usage / 100, 1.0))

        if monthly_spending > current_budget:
            st.error(
                f"You exceeded your monthly budget by "
                f"{currency(abs(remaining))}."
            )
        elif usage >= 80:
            st.warning(
                f"You have used {usage:.1f}% of your monthly budget. "
                "Consider reducing additional spending."
            )
        else:
            st.success(
                f"You have used {usage:.1f}% of your monthly budget."
            )
    else:
        st.info(
            "Set a monthly budget to start tracking your spending."
        )

    st.divider()

    section_heading(
        "02 / CATEGORY LIMITS",
        "Category Budgets",
        "Set individual spending limits for different expense categories."
    )

    categories = [
        "Food & Groceries",
        "Shopping",
        "Transport",
        "Healthcare",
        "Entertainment",
        "Bills",
        "Other"
    ]

    category_budgets = get_category_budgets(month_key)

    with st.form("category_budget_form"):
        selected_category = st.selectbox(
            "Choose Expense Category",
            categories
        )

        existing_category_budget = category_budgets.get(
            selected_category,
            0.0
        )

        category_budget_input = st.number_input(
            "Category Budget (₹)",
            min_value=0.0,
            value=float(existing_category_budget),
            step=100.0
        )

        save_category = st.form_submit_button(
            "SAVE CATEGORY BUDGET",
            type="primary",
            use_container_width=True
        )

        if save_category:
            if category_budget_input <= 0:
                st.error("Enter a budget greater than zero.")
            else:
                set_category_budget(
                    month_key,
                    selected_category,
                    category_budget_input
                )

                st.success(
                    f"{selected_category} budget saved successfully!"
                )

                st.rerun()

    st.divider()

    section_heading(
        "03 / BUDGET PERFORMANCE",
        "Category Budget Overview"
    )

    category_budgets = get_category_budgets(month_key)

    if not category_budgets:
        st.info(
            "No category budgets set for this month yet."
        )
    else:
        for category_name, category_limit in category_budgets.items():
            category_spending = (
                float(
                    month_df.loc[
                        month_df["category"] == category_name,
                        "total"
                    ].sum()
                )
                if not month_df.empty
                else 0.0
            )

            category_remaining = category_limit - category_spending
            category_usage = category_spending / category_limit * 100

            with st.container(border=True):
                st.markdown(f"**{category_name}**")

                col1, col2, col3 = st.columns(3)
                col1.metric("Budget", currency(category_limit))
                col2.metric("Spent", currency(category_spending))
                col3.metric("Remaining", currency(category_remaining))

                st.progress(min(category_usage / 100, 1.0))

                if category_spending > category_limit:
                    st.error(
                        f"Budget exceeded by "
                        f"{currency(abs(category_remaining))}."
                    )
                elif category_usage >= 80:
                    st.warning(
                        f"{category_usage:.1f}% of the budget has been used."
                    )
                else:
                    st.success(
                        f"{category_usage:.1f}% of the budget has been used."
                    )

    st.divider()

    section_heading(
        "04 / MONTHLY RECORDS",
        "Expenses This Month"
    )

    if month_df.empty:
        st.info(
            "No expenses recorded for the selected month."
        )
    else:
        st.dataframe(
            month_df[
                ["date", "merchant", "category", "total"]
            ].sort_values("date", ascending=False),
            width="stretch",
            hide_index=True
        )


# =========================================================
# FOOTER
# =========================================================

st.divider()

st.markdown(
    """
    <div class="snap-footer">
        SNAPSPEND · Smart Expense Scanner
        <br>
        Built with Python, Streamlit, SQLite & Apple Vision
    </div>
    """,
    unsafe_allow_html=True
)
