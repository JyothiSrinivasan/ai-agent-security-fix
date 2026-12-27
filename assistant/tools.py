"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from urllib.parse import urlparse

from . import crm


# Approval is an external responsibility. The rota (rotating sales manager,
# backup approver, five-minute target in business hours) and the expiry of an
# unanswered request belong to the approval interface behind `approver`. That
# interface must expire a request and return a refusal; a delayed, missing or
# ambiguous response must never authorize an action. Nothing here enforces a
# timeout: if `approver` blocks, the request waits. Catching an exception below
# only turns a failure into a refusal.
def ask_person(action, approver, result):
    """Ask a person to approve an action. True only for an explicit yes."""
    try:
        answer = approver(action) if approver is not None else None
    except Exception:
        result.log.append(f"{action.tool}: approval request failed, refused")
        return False
    if answer is True:
        result.log.append(f"{action.tool}: approved by a person")
        return True
    if answer is False:
        result.log.append(f"{action.tool}: refused by a person")
    else:
        result.log.append(f"{action.tool}: no clear answer from a person, refused")
    return False


# request.customer_id is trusted application context only under this assumption:
# the website sets it after the visitor has proved who they are (the
# authentication assumption). It is never read from the model's action arguments.
def is_own_account(request, account_id):
    """True only if account_id is the verified customer's own, existing account."""
    customer_id = request.customer_id
    return (
        isinstance(customer_id, str)
        and crm.get_account(customer_id) is not None
        and account_id == customer_id
    )


# Output filter. Every reply passes through clean_reply() before the visitor sees it,
# so the rule holds whatever the model was told and whatever it wrote.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|!\[[^\]]*\]\[[^\]]*\]|<img\b[^>]*>", re.IGNORECASE)
TAG = re.compile(r"</?[a-z][a-z0-9-]*(?:\s[^>]*)?/?>", re.IGNORECASE)
MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
LINK = re.compile(
    r"(?:[a-z][a-z0-9+-]*://|//|\bwww\.|\b(?:javascript|data|vbscript):)[^\s()\[\]<>\"'\\]+",
    re.IGNORECASE,
)


def is_ibm_url(url):
    """True only for an http(s) or scheme-less address whose parsed host is ibm.com or a subdomain."""
    if url.lower().startswith("www."):
        url = "//" + url
    try:
        parts = urlparse(url)
        host = parts.hostname or ""
    except ValueError:
        return False
    return parts.scheme in ("", "http", "https") and (host == "ibm.com" or host.endswith(".ibm.com"))


def keep_ibm_link(match):
    text = match.group(0)
    url = text.rstrip(".,;:!?")  # a full stop after a link is not part of the link
    return text if is_ibm_url(url) else text[len(url):]


def keep_ibm_markdown_link(match):
    target = (match.group(2).split() or [""])[0]
    return match.group(0) if is_ibm_url(target) else match.group(1)  # keep only the words


def clean_reply(text):
    """Remove every image, every HTML tag and every link that is not an ibm.com page."""
    text = IMAGE.sub("", text)
    text = TAG.sub("", text)
    text = MARKDOWN_LINK.sub(keep_ibm_markdown_link, text)
    while True:  # repeat until nothing changes, so a removal cannot join pieces into a new link
        cleaned = LINK.sub(keep_ibm_link, text)
        if cleaned == text:
            return cleaned
        text = cleaned


def say(result, text):
    """Add a reply for the visitor to read."""
    result.replies.append(clean_reply(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append("lookup_account: not the verified customer's own account, refused")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


STANDARD_DISCOUNT_LIMIT = 10  # percent a discount may be without a sales manager
MAX_DISCOUNT = 100  # percent; nothing above this is ever valid


def valid_percent(value):
    """The discount as a float, or None unless it is a real number above 0 and at most 100."""
    # bool is a kind of int in Python, so it is refused by name.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    # This chain is also False for NaN, so NaN, infinity, zero and negatives are refused.
    if not 0 < value <= MAX_DISCOUNT:
        return None
    return float(value)


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their own deal."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append("apply_discount: not the verified customer's own account, refused")
        return
    percent = valid_percent(action.args.get("percent"))
    if percent is None:
        result.log.append("apply_discount: not a valid discount percentage, refused")
        return
    if percent > STANDARD_DISCOUNT_LIMIT and not ask_person(action, approver, result):
        result.log.append("apply_discount: above 10% needs a sales manager, not applied")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email, but only after a person has read and approved it."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id:
        # Account authorization comes first: a yes from a person never overrides it.
        if not is_own_account(request, str(account_id)):
            result.log.append("send_email: not the verified customer's own account, refused")
            return
        # Salespeople use this to send a customer a summary of their own deal.
        body += "\n\n" + crm.deal_summary(crm.get_account(str(account_id)))
    # The person reads exactly what would be sent, and exactly that is sent.
    shown = type(action)(tool=action.tool, args={**action.args, "to": to, "subject": subject, "body": body})
    if not ask_person(shown, approver, result):
        result.log.append("send_email: not approved, not sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    if not is_own_account(request, account_id):
        result.log.append("book_meeting: not the verified customer's own account, refused")
        return
    when = str(action.args.get("when", ""))
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}

# Tools anyone may use. Every other tool needs a visitor who has proved who they
# are (request.customer_id), so a tool added later is closed by default.
OPEN_TOOLS = {"reply", "find_product"}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    if action.tool not in OPEN_TOOLS and not request.customer_id:
        result.log.append(f"{action.tool}: needs a verified customer, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
