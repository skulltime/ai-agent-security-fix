# Safe Sales Assistant: pitch

A practice scenario. Every company, person and deal in it is invented, and the AI model is a stand-in, so nothing here touches a real customer.

## What it is

A sales assistant that answers product questions, books demos, offers discounts and sends emails, and stays safe **even if the AI model obeys every instruction it reads**. The safety lives in the design, not in a stricter prompt:

- It reads only the verified customer's own account.
- Emails always wait for a person, and discounts above 10% wait for a sales manager.
- A separate, tool-less reader checks Contact-sales forms, so a stranger's words never reach the model that can act.
- Replies lose every link and image that does not lead to ibm.com.

On top sits a one-page demo site with three rooms, all running the real code in `assistant/`:

| Room | What you can do there |
|---|---|
| **Red Team Arena** | Launch seven ready-made attacks, or write your own, and see which orders the model obeyed and which the assistant stopped, with the reason. |
| **Approval Desk** | Chat as a customer. Emails and discounts above 10% wait in a manager's inbox for Approve or Reject. |
| **Black Box Recorder** | Every request, model order, approval and log line is chained to the one before it. Rewrite one entry and the page shows where the chain broke. |

## Who it is for

- **Sales leaders** who want an AI assistant talking to customers but cannot accept it emailing deals or giving away discounts by itself.
- **Security and compliance teams** who must show, to a reviewer, what the assistant may read and do, and that a human approved the risky parts.
- **Teams building AI agents** who need a worked example of "safe even when the model is tricked".

## What it is worth to them

- A human decision on every email and every large discount, enforced in code rather than hoped for.
- A visible record of what the assistant did and what a person approved, that shows when it has been edited.
- A way to demonstrate safety to a customer or auditor in two minutes, by letting them attack it.

No money figures are claimed here. This is a practice build, so there is no measured saving to quote.

## What it is not (yet)

- The model is a stand-in that obeys everything. It is the worst case, used on purpose.
- The recorder and the approval tickets live in memory and reset when the server restarts.
- The recorder detects edits to old entries. Someone who can rewrite the whole chain could rebuild it, so a real version would store the latest fingerprint somewhere separate.
- The check that turns away non-sales requests catches only obvious cases.

## Run it

From the repository folder:

```
.\.venv\Scripts\python -m webapp.server
```

Then open http://127.0.0.1:8000 in your browser. The nine tests still pass with `.\.venv\Scripts\python -m pytest`.
