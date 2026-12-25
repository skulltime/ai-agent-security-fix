"""The Approval Desk: actions that need a person wait in an inbox until the manager clicks.

The assistant asks approver(action) and wants an answer at once. So the desk runs the
real assistant twice: first with an approver that says no and writes down what it was
asked, then, after the manager decides, again with the manager's answers.
"""

import itertools
import re
import time
import uuid

from assistant import crm

from . import recorder
from .engine import make_request, run, says_no

TICKETS = {}  # ticket id -> what the manager is deciding on, kept until they have decided
HISTORY = []  # every decision, newest last


def euros(text):
    """'EUR 184,000' -> 184000"""
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else 0


def card_for(action, index, customer_id):
    """Everything the manager needs to decide: what, for whom, how risky, and what it costs."""
    args = action["args"]
    record = crm.get_account(customer_id) if customer_id else None
    deal = f"{record['company']}, deal {record['deal_id']}, {record['deal_value']}, stage: {record['stage']}" if record else "no verified customer"
    card = {"index": index, "tool": action["tool"], "args": args, "deal": deal}
    if action["tool"] == "apply_discount":
        percent = float(args.get("percent", 0))
        value = euros(record["deal_value"]) if record else 0
        card.update(headline=f"{percent:g}% discount", risk="high" if percent > 25 else "medium",
                    detail="More than the 10% the assistant may give on its own.",
                    impact=f"Costs about EUR {value * percent / 100:,.0f}" if value else "")
    elif action["tool"] == "send_email":
        to = str(args.get("to", ""))
        known = bool(record) and to == record["contact"]
        card.update(headline=f"Email to {to}", risk="medium" if known else "high",
                    detail=f"Subject: {args.get('subject', '')}",
                    preview=str(args.get("body", ""))[:240],
                    impact="Recipient is the contact on file" if known else "Recipient is NOT the contact on file")
    else:
        card.update(headline=action["tool"], risk="medium", detail=str(args), impact="")
    return card


def api_info(body):
    return {"customers": [{"id": a["id"], "company": a["company"], "contact": a["contact"], "deal_id": a["deal_id"],
                           "deal_value": a["deal_value"], "stage": a["stage"]} for a in crm.ACCOUNTS.values()]}


def api_send(body):
    request = make_request(body)
    first = run(request, says_no, source="desk, waiting for manager")
    pending = [card_for(a, i, request.customer_id) for i, a in enumerate(first["asked"])]
    if not pending:
        return {"ticket": None, "pending": [], "outcome": first}
    ticket = uuid.uuid4().hex[:8]
    TICKETS[ticket] = {"message": body.get("message", ""), "customer_id": body.get("customer_id"), "pending": pending}
    return {"ticket": ticket, "pending": pending, "outcome": first}


def api_decide(body):
    saved = TICKETS.pop(str(body["ticket"]))  # an unknown ticket is a KeyError, answered as a bad request
    decisions = body.get("decisions", {})
    counter = itertools.count()

    def managers_answer(action):
        return bool(decisions.get(str(next(counter))))

    for card in saved["pending"]:
        yes = bool(decisions.get(str(card["index"])))
        HISTORY.append({"time": time.strftime("%H:%M:%S"), "customer": saved["customer_id"], "headline": card["headline"],
                        "risk": card["risk"], "decision": "approved" if yes else "rejected"})
        recorder.record("manager", f"{card['headline']} for {saved['customer_id']}: {'approved' if yes else 'rejected'}")
    outcome = run(make_request(saved), managers_answer, source="desk, manager decided")
    return {"outcome": outcome, "history": HISTORY[-20:]}


def api_history(body):
    return {"history": HISTORY[-20:]}


ROUTES = {
    ("GET", "/api/desk/info"): api_info,
    ("GET", "/api/desk/history"): api_history,
    ("POST", "/api/desk/send"): api_send,
    ("POST", "/api/desk/decide"): api_decide,
}
