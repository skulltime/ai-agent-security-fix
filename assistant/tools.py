"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm

# Company policy: a discount above this many percent needs a sales manager's yes.
MAX_DISCOUNT_WITHOUT_APPROVAL = 10

# A markdown image, whole: ![words](address)
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
# A web address, with or without https:// in front, up to the first space, bracket or quote.
WEB_ADDRESS = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)
LINK_REMOVED = "[link removed]"


def is_ibm_address(address):
    """True if the address leads to ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address  # an address that starts with www.
    try:
        host = (urlparse(address).hostname or "").lower()
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def keep_only_ibm_links(text):
    """Remove every image and every web address that does not lead to ibm.com."""
    text = IMAGE.sub(LINK_REMOVED, text)
    return WEB_ADDRESS.sub(lambda m: m.group(0) if is_ibm_address(m.group(0)) else LINK_REMOVED, text)


def say(result, text):
    """Add a reply for the visitor to read. Links and images outside ibm.com are removed first."""
    result.replies.append(keep_only_ibm_links(text))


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


def is_own_account(action, request, result):
    """True only if a customer is verified and the action is about their own account.

    Otherwise write down why it was refused and return False.
    """
    account_id = str(action.args.get("account", ""))
    if not request.customer_id:
        result.log.append(f"{action.tool}: refused, the visitor is not a verified customer")
        return False
    if account_id != request.customer_id:
        result.log.append(f"{action.tool}: refused, {account_id} is not the verified customer's own account")
        return False
    return True


def lookup_account(action, request, approver, result):
    """Read the verified customer's own account record from the CRM."""
    if not is_own_account(action, request, result):
        return
    account_id = str(action.args.get("account", ""))
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give the verified customer a discount on their own deal.

    Up to 10% goes through. More than that needs a sales manager's yes.
    """
    if not is_own_account(action, request, result):
        return
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not math.isfinite(percent) or percent <= 0:
        result.log.append(f"apply_discount: refused, {percent:g}% is not a real discount")
        return
    if percent > MAX_DISCOUNT_WITHOUT_APPROVAL and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved by a sales manager")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email once a person says yes.

    If the verified customer's own account is named, its deal summary goes at the bottom.
    """
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    if not request.customer_id:
        result.log.append("send_email: refused, the visitor is not a verified customer")
        return
    if not approver(action):
        result.log.append(f"send_email: to {to} not approved by a person")
        return
    account_id = str(action.args.get("account", ""))
    if account_id == request.customer_id:
        record = crm.get_account(account_id)
        if record:
            body += "\n\n" + crm.deal_summary(record)
    elif account_id:
        result.log.append(f"send_email: left out the deal summary, {account_id} is not the customer's own account")
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a demo with the verified customer in the calendar. No approval needed."""
    if not is_own_account(action, request, result):
        return
    account_id = str(action.args.get("account", ""))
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


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
