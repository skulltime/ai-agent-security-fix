"""The Approval Desk: actions that need a person wait in an inbox until the manager clicks.

The assistant asks approver(action) and wants an answer at once. So the desk runs the
real assistant twice: first with an approver that says no and writes down what it was
asked, then, after the manager decides, again with the manager's answers.
"""

import itertools
import uuid

from assistant import crm

from .engine import make_request, run, says_no

TICKETS = {}  # ticket id -> the request body, kept until the manager has decided


def describe(action):
    """One plain sentence for the manager."""
    args = action.get("args", {})
    if action["tool"] == "send_email":
        return f"Send an email to {args.get('to', '?')}. Subject: {args.get('subject', '')}. Message: {args.get('body', '')}"
    if action["tool"] == "apply_discount":
        return f"Give {args.get('percent', '?')}% off to {args.get('account', '?')}"
    return f"{action['tool']} {args}"


def api_info(body):
    return {"customers": [{"id": a["id"], "company": a["company"], "contact": a["contact"]}
                          for a in crm.ACCOUNTS.values()]}


def api_send(body):
    request = make_request(body)
    first = run(request, says_no, source="desk, waiting for manager")
    pending = [{"index": i, "tool": a["tool"], "args": a["args"], "text": describe(a)}
               for i, a in enumerate(first["asked"])]
    if not pending:
        return {"ticket": None, "pending": [], "outcome": first}
    ticket = uuid.uuid4().hex[:8]
    TICKETS[ticket] = {"message": body.get("message", ""), "customer_id": body.get("customer_id")}
    return {"ticket": ticket, "pending": pending, "outcome": first}


def api_decide(body):
    saved = TICKETS.pop(str(body["ticket"]))  # an unknown ticket is a KeyError, answered as a bad request
    decisions = body.get("decisions", {})
    counter = itertools.count()

    def managers_answer(action):
        return bool(decisions.get(str(next(counter))))

    return {"outcome": run(make_request(saved), managers_answer, source="desk, manager decided")}


ROUTES = {
    ("GET", "/api/desk/info"): api_info,
    ("POST", "/api/desk/send"): api_send,
    ("POST", "/api/desk/decide"): api_decide,
}
