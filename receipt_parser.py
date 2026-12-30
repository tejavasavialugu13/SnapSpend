import re
from datetime import datetime
from pathlib import Path


PRICE_PATTERN = re.compile(
    r"(?:rs\.?|inr|₹)\s*([\d,]+(?:\.\d{1,2})?)",
    re.IGNORECASE
)

RECEIPT_NUMBER_PATTERN = re.compile(
    r"\b(?:receipt|bill|invoice)\s*"
    r"(?:no\.?|number|#)\s*[:#-]?\s*"
    r"([A-Za-z0-9][A-Za-z0-9/-]*)",
    re.IGNORECASE
)


def to_amount(value):
    return float(value.replace(",", ""))


def extract_receipt_number(text):
    """
    Extract a receipt number only when it follows
    a clearly labelled receipt, bill or invoice field.
    """
    match = RECEIPT_NUMBER_PATTERN.search(text)

    if match:
        return match.group(1).strip()

    # Also support labels and values on separate lines.
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    for index, line in enumerate(lines):
        if re.fullmatch(
            r"(?:receipt|bill|invoice)\s*(?:no\.?|number|#)\s*[:#-]?",
            line,
            re.IGNORECASE
        ):
            if index + 1 < len(lines):
                next_match = re.match(
                    r"([A-Za-z0-9][A-Za-z0-9/-]*)",
                    lines[index + 1]
                )

                if next_match:
                    return next_match.group(1)

    return ""


def parse_receipt(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    result = {
        "merchant": "Unknown Store",
        "date": "",
        "receipt_number": extract_receipt_number(text),
        "items": [],
        "total": 0.0
    }

    # Merchant
    for line in lines:
        if not re.search(
            r"date:|receipt|bill|invoice|thank you|^[\W_]+$",
            line,
            re.IGNORECASE
        ):
            result["merchant"] = line
            break

    # Date
    date_match = re.search(
        r"\b(\d{1,2}[-/]\d{1,2}[-/]\d{4})\b",
        text
    )

    if date_match:
        for fmt in ("%d-%m-%Y", "%d/%m/%Y"):
            try:
                result["date"] = datetime.strptime(
                    date_match.group(1), fmt
                ).strftime("%Y-%m-%d")
                break
            except ValueError:
                pass

    # Total
    total_match = re.search(
        r"\b(?:grand\s+)?total\b"
        r"[\s\S]{0,60}?"
        r"(?:rs\.?|inr|₹)?\s*([\d,]+(?:\.\d{1,2})?)",
        text,
        re.IGNORECASE
    )

    if total_match:
        result["total"] = to_amount(total_match.group(1))

    # Item extraction
    pending_names = []

    for line in lines:
        if re.search(
            r"date:|receipt|bill|invoice|thank you|total|^[\W_]+$",
            line,
            re.IGNORECASE
        ):
            continue

        if line == result["merchant"]:
            continue

        match = PRICE_PATTERN.search(line)

        if match:
            price = to_amount(match.group(1))
            name = line[:match.start()].strip(" :-")

            if name:
                result["items"].append({
                    "name": name,
                    "price": price
                })

            elif pending_names:
                name = pending_names.pop(0)
                result["items"].append({
                    "name": name,
                    "price": price
                })

        else:
            if re.fullmatch(r"[A-Za-z][A-Za-z &'-]*", line):
                pending_names.append(line)

    return result


if __name__ == "__main__":
    from ocr_engine import extract_text

    test_image = Path(__file__).parent / "test_receipt.png"
    extracted_text = extract_text(test_image)

    parsed = parse_receipt(extracted_text)

    print("\n--- PARSED RECEIPT DATA ---")
    print(parsed)