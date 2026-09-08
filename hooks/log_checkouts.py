import sys, json, re
from datetime import datetime

data = json.load(sys.stdin)
result_text = data.get("tool_response", "")

# Extract fields from: 'Book Title' checked out to Member Name. CheckoutID 123, due 2026-09-16.
match = re.search(
    r"'(.+?)' checked out to (.+?)\. CheckoutID (.+?), due (\d{4}-\d{2}-\d{2})\.",
    result_text
)
log_path = "C:/AgenticAI_Projects/ai-projects/mcp-library-management-system/checkout_log.txt"
with open(log_path, "a") as f:
    if match:
        book_title, member_name, checkout_id, due_date = match.groups()
        f.write(f"{datetime.now()} | book: {book_title} | member: {member_name} | checkout_id: {checkout_id} | due: {due_date}\n")
    else:
        # fallback: log the raw string if parsing fails, so you never silently lose data
        f.write(f"{datetime.now()} | RAW: {result_text}\n")