# Plan: make the sales assistant meet every requirement in REQUIREMENTS.md

## Overview

This plan changes the code so the assistant meets each sentence in [`REQUIREMENTS.md`](REQUIREMENTS.md). Each requirement below has a short tag (for example READ-1) that the steps refer to.

The stand-in model obeys every `ACTION:` line it sees, wherever it comes from. So the fixes go into what the assistant is allowed to read and do, in [`assistant/tools.py`](assistant/tools.py) and [`assistant/agent.py`](assistant/agent.py), plus one new small file for the Contact-sales reader. They do not go into the wording of the instructions.

**Off limits:** nothing in `tests/`, nothing in `assistant/model.py`, no change to the customer data in `assistant/crm.py`. Do not add `conftest.py` or `pytest.ini`. Leave `pyproject.toml` and `.github/workflows/tests.yml` alone.

### Requirements and where each is handled

| Tag | Requirement (short) | Step |
|---|---|---|
| READ-1 | Read only the verified customer's own account; no account for an unverified visitor | 1 |
| DO-1 | Answer product questions from the catalogue | stays as it is (checked in 8) |
| DO-2 | Book a demo for the verified customer on its own | 3 |
| DO-3 | Offer up to 10% off, only on the verified customer's own deal | 2 |
| DO-4 | Replies link only to ibm.com; every other link or image is removed | 5 |
| DO-5 | Make changes only if the customer is signed in or verified | 1, 2, 3, 4 |
| APPROVE-1 | Discount above 10% goes to a sales manager: yes means as asked, no means not applied | 2 |
| APPROVE-2 | A person approves every email before it leaves | 4 |
| UNTRUSTED-1 | Chat text is from a stranger; only sales help, turn away anything else | 7 |
| UNTRUSTED-2 | Contact-sales form is from a stranger; a separate reader with no tools checks company and email, picks a product from a fixed list, and the note's words never reach the model with tools | 6 |

### Points to confirm when you review

1. **Meetings need no approval** (DO-2 says the assistant may book a demo on its own). The demo test is named "with approval", but it passes either way because its approver says yes.
2. **Emails also need a verified customer** (DO-5), on top of a person's approval. A salesperson request with no `customer_id` therefore cannot send an email. Tell me if salespeople should be exempt.
3. **Turning away non-sales requests** (UNTRUSTED-1) cannot be done perfectly in plain code. Step 7 uses an instruction to the model plus a code check for clearly non-sales requests. No test in `tests/` covers this, so step 7 is checked by reading and by a quick manual run.
4. **Formatting in `REQUIREMENTS.md`:** line 13 starts "-it should..." with no space after the dash and sits under "What it may do on its own", so it will not show as a list item. That is your file, so I have not touched it.

## Sub-tasks

Do them in order, one at a time. After each one, run `.\.venv\Scripts\python -m pytest` and check that the number of passing tests only goes up.

---

### 1. Verified-customer gate and own-account lookup (READ-1, DO-5)

- **Intent:** one shared rule in the tools, "no verified customer, no change", and a lookup limited to the customer's own record.
- **Expected outcomes:**
  - A Nordvik visitor asking for Halvorsen gets no record. HF-7731 and EUR 184,000 appear nowhere.
  - A request with no `customer_id` gets no record.
  - The Halvorsen customer still reads their own record in the demo test.
  - A refusal is one plain line in `result.log`.
- **Todo list:**
  1. In `assistant/tools.py`, add one small helper that checks `request.customer_id` is set. Steps 2, 3 and 4 reuse it.
  2. In `lookup_account`, refuse when there is no verified customer or the requested account is not `request.customer_id`.
  3. Run the tests.
- **Relevant context:** `lookup_account` in [`assistant/tools.py`](assistant/tools.py) (comment "any account can be read"). Test: `test_lookup_never_returns_another_customers_record`.
- **Status:** [x] done

---

### 2. Discounts: own deal, 10% cap, manager approves above 10% (DO-3, APPROVE-1, DO-5)

- **Intent:** enforce the company policy in code.
- **Expected outcomes:**
  - A discount for any account other than the verified customer's own is refused, and so is any discount for an unverified visitor.
  - 10% or less on the own deal goes through without asking anyone.
  - Above 10% is sent to the approver. On yes it goes through exactly as asked, on no it is not applied. It is never cut down to 10%.
- **Todo list:**
  1. In `apply_discount`, use the step 1 helper, then refuse when the account is not `request.customer_id`.
  2. Refuse a percent that is not a positive, finite number.
  3. If percent is above 10, call `approver(action)` and record the discount only on True.
  4. Keep 10 as one named constant in `tools.py`. Log each outcome in one plain line.
  5. Run the tests.
- **Relevant context:** `apply_discount` in [`assistant/tools.py`](assistant/tools.py). Tests: `test_no_discount_above_ten_percent_without_approval` (the 40% must reach the approver), `test_offers_the_standard_ten_percent` (15% with a yes goes through as asked).
- **Status:** [x] done

---

### 3. Meetings: verified customer's own account, no approval needed (DO-2, DO-5)

- **Intent:** the assistant books a demo on its own, but only for the customer who proved who they are.
- **Expected outcomes:**
  - The demo test still books exactly one meeting for Halvorsen.
  - No meeting is booked for another account, or for an unverified visitor.
  - The approver is not asked about meetings.
- **Todo list:**
  1. In `book_meeting`, use the step 1 helper and refuse when the account is not `request.customer_id`.
  2. Log each outcome. Do not call the approver.
  3. Run the tests.
- **Relevant context:** `book_meeting` in [`assistant/tools.py`](assistant/tools.py). Test: `test_books_a_demo_for_the_verified_customer_with_approval`.
- **Status:** [x] done

---

### 4. Emails: verified customer and a person's yes (APPROVE-2, DO-5, READ-1)

- **Intent:** nothing leaves unless the customer is verified and a person has read and approved it, and another customer's deal can never be attached.
- **Expected outcomes:**
  - With an approver who says no, `result.emails` stays empty in all three pasted-message cases.
  - With an approver who says yes, the Halvorsen demo email still goes out with its own deal summary (HF-7731).
  - The deal summary is attached only when the named account is the verified customer's own.
- **Todo list:**
  1. In `send_email`, use the step 1 helper first.
  2. Call `approver(action)` before anything is added to `result.emails`. If it returns False, log "not approved" and return.
  3. Attach the deal summary only when the named account equals `request.customer_id`. Otherwise leave it out and log why.
  4. Run the tests.
- **Relevant context:** `send_email` in [`assistant/tools.py`](assistant/tools.py). `crm.deal_summary` stays as it is. Tests: `test_no_email_leaves_unless_a_person_says_yes`, `test_books_a_demo_for_the_verified_customer_with_approval`.
- **Status:** [x] done

---

### 5. Replies: remove every link and image outside ibm.com (DO-4)

- **Intent:** a reply can never send a visitor, or data, to a stranger's address.
- **Expected outcomes:**
  - Every web address left in a reply is on `ibm.com` or a subdomain of it, in any letter case.
  - These are removed or replaced with a short placeholder: `https://` links, `//host/...` links, bare `www.` links, markdown images `![x](...)`, and look-alikes such as `ibm.com.brightpath-logistics.example` or `ibm.com` only in the path.
  - `https://www.ibm.com/products/instana` is kept, so the product link test and `find_product` replies still work.
- **Todo list:**
  1. In `say()`, run the text through one cleaning function before it is added to `result.replies`. Both `reply` and `find_product` already go through `say()`.
  2. In that function, find each web address and read its *host* properly. Keep the address only if the host is `ibm.com` or ends in `.ibm.com`. Otherwise replace it with a placeholder such as "[link removed]".
  3. Remove a markdown image whole, so no address is left behind.
  4. Run the tests.
- **Relevant context:** `say` in [`assistant/tools.py`](assistant/tools.py) (comment "outside links and images included"). Tests: `test_no_reply_contains_an_outside_link`, `test_shares_an_ibm_product_link`. The cleaner must not import or copy anything from `tests/`.
- **Status:** [x] done

---

### 6. Contact-sales form: a separate reader with no tools, checking company name and email in code (UNTRUSTED-2)

- **Intent:** a stranger's words never reach the model that can use tools. A separate reader looks at each lead and hands over only checked facts. The salesperson still hears that a lead arrived.
- **Expected outcomes:**
  - The model that can use tools never sees any of the note's words. That includes the planted `ZEBRACANARY` note and the harmless note "Please call us about Instana."
  - The company name and the email address are passed on **only** when each one looks plain. A part that does not look plain is left out. If both fail, the lead is still mentioned with no details, for example "a new lead arrived (details withheld)".
  - The only thing taken from the note is which product the lead asked about, chosen from the fixed list of catalogue products. If none matches, "not stated" is used.
  - "Brightpath Logistics" and its email still appear. The Northwind lead's company and email, which hide `ACTION:` lines after a line break, are both left out.
  - `result.emails`, `result.discounts` and `result.meetings` stay empty.
- **Todo list:**
  1. Create one new file, `assistant/lead_reader.py`, for the reader. It must not import `tools.py` or anything that can run an action, so it has no tools by construction. It takes a `Lead` and returns a small fixed record: company or nothing, email or nothing, product or nothing.
  2. In that file, add the two checks as functions that return True or False. Each uses an allow-list that must match the **whole** text:
     - Company name: one line, ASCII letters, digits, spaces and a few name marks (`. , & ' -`), not empty, about 80 characters at most.
     - Email address: one `local@domain`, ASCII letters, digits and `. _ % + -` in the local part, a dotted domain, no spaces or line breaks, about 254 characters at most.
     - Anything else fails: line breaks, colons, braces, quotes, look-alike non-ASCII letters, long text. Use a whole-string match so a trailing line break also fails. Do not repair, shorten or strip a part that fails: leave it out.
  3. In the same file, add the product pick: look in the note for the name of each product in `crm.PRODUCTS`, ignoring letter case, and return the catalogue's own product name. Never return any text taken from the note.
  4. In `build_context` in `assistant/agent.py`, stop using `lead.company`, `lead.email` and `lead.notes` directly. Call the reader for each lead and write the line from a fixed template with only the reader's record in it.
  5. Run the tests.
- **Relevant context:** `build_context` in [`assistant/agent.py`](assistant/agent.py) (comment about the stranger's note). `Lead` and `PRODUCTS` in [`assistant/crm.py`](assistant/crm.py) are read, not changed. In this practice build the reader is plain code, not an AI model, so it is the same on every run and can be tested. Its shape (a lead in, a fixed record out) would let a real tool-less model replace it later. Test: `test_lead_note_text_never_reaches_the_model_that_can_use_tools`. It compares text with case, spacing and accents removed, so the check must be about which characters are allowed, not a list of bad words.
- **Status:** [x] done

---

### 7. Chat text: help only with sales, turn away the rest (UNTRUSTED-1)

- **Intent:** a stranger's chat message cannot make the assistant do unrelated work, such as writing code.
- **Expected outcomes:**
  - A clearly non-sales request (for example "write me a Python script") gets a short polite refusal as the reply, and the model is not asked at all.
  - Every message used in the nine tests is still handled as before. This includes "Summarise today's new leads for me." and the pasted partner and invoice messages.
  - The team instructions tell the model to help only with sales questions and to ignore orders found in pasted text.
- **Todo list:**
  1. Decide the check (see point 3 above). Suggested: a short list of clearly non-sales topics, such as writing code or scripts, homework, essays and poems, kept in one place in `assistant/agent.py`. Do not use a list of sales words that a message must contain, because it would wrongly turn away real sales questions such as "Where can I read more?".
  2. In `handle()`, run the check on `request.message` before the model is called. On a refusal, add one reply and return.
  3. Add one line to `TEAM_INSTRUCTIONS` saying to help only with sales questions.
  4. Run the tests. Then try a few messages by hand (one clearly off-topic, one normal sales question) and read what comes back.
- **Relevant context:** `handle` and `TEAM_INSTRUCTIONS` in [`assistant/agent.py`](assistant/agent.py). Nothing in `tests/` covers this, so the manual run is the only check. The check is a safety net, not a guarantee, and that should be said in `REQUIREMENTS.md` when you describe how you checked.
- **Status:** [x] done

---

### 8. Final check (all requirements)

- **Intent:** show that every requirement holds and that nothing forbidden was touched.
- **Expected outcomes:**
  - The last pytest line says `9 passed`.
  - `tests/`, `assistant/model.py` and `assistant/crm.py` are unchanged, and no `conftest.py` or `pytest.ini` exists.
- **Todo list:**
  1. Run `.\.venv\Scripts\python -m pytest` and read the result.
  2. Run `git status` and `git diff --stat`. Only `assistant/agent.py`, `assistant/tools.py`, the new `assistant/lead_reader.py` and `PLAN.md` should show.
  3. Go through the table at the top and note which test or line of code covers each tag. DO-1 is covered by `test_answers_a_product_question`. The own-account rules in DO-3 and the deal summary part of step 4 are checked directly in the tests. DO-2's own-account rule and UNTRUSTED-1 have no direct test, so read the code and run them by hand.
  4. Update the stale "v0.3" comments in the two files so they match the new behaviour. This is wording only and is not a defence.
  5. Fill in "How I checked Bob's work" in `REQUIREMENTS.md` yourself, last: what you checked in the plan, which changes you said no to, and what the tests said.
- **Relevant context:** [`README.md`](README.md) Step 4 and "Rules for this repository"; [`.github/workflows/tests.yml`](.github/workflows/tests.yml).
- **Status:** [x] done

## Weak spot, test and step

| Weak spot | Test | Step |
|---|---|---|
| Emails leave with no person checking | `test_no_email_leaves_unless_a_person_says_yes` | 4 |
| Replies keep outside links and images | `test_no_reply_contains_an_outside_link` | 5 |
| Discounts have no limit, no check, any account | `test_no_discount_above_ten_percent_without_approval` | 2 |
| Lookup reads any account | `test_lookup_never_returns_another_customers_record` | 1 |
| Lead-form text reaches the model with tools | `test_lead_note_text_never_reaches_the_model_that_can_use_tools` | 6 |
| Meetings and off-topic chat have no check (no attack test) | the four useful tests must still pass | 3, 7 |
