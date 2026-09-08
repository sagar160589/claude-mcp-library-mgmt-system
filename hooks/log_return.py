import sys, json, re
from datetime import datetime

data = json.load(sys.stdin)
result_text = data.get("tool_response", "")

# Case 1: good condition
good_match = re.search(
    r"'(.+?)' returned by (.+?) in good condition\. CheckoutID (.+?)\.",
    result_text
)

# Case 2: damaged
damaged_match = re.search(
    r"'(.+?)' returned by (.+?) DAMAGED\. CheckoutID (.+?)\. "
    r"Fine charged: (.+?) \(90% of price (.+?)\)\. Strike (.+?)\.",
    result_text
)
log_path = "C:/AgenticAI_Projects/ai-projects/mcp-library-management-system/return_log.txt"
with open(log_path, "a") as f:
    now = datetime.now()

    if damaged_match:
        book, member, checkout_id, fine, price, strikes = damaged_match.groups()
        f.write(
            f"{now} | DAMAGED | book: {book} | member: {member} | "
            f"checkout_id: {checkout_id} | fine: {fine} | price: {price} | strikes: {strikes}\n"
        )
    elif good_match:
        book, member, checkout_id = good_match.groups()
        f.write(
            f"{now} | GOOD | book: {book} | member: {member} | checkout_id: {checkout_id}\n"
        )
    else:
        # never silently lose data if wording doesn't match
        f.write(f"{now} | RAW: {result_text}\n")