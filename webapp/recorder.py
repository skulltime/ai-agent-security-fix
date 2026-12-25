"""The Black Box Recorder: a log where every entry is locked to the one before it.

Each entry stores a hash made from its own content and the previous entry's hash.
Change any old entry and its hash no longer matches, so the break shows up.
"""

import hashlib
import threading
import time

GENESIS = "0" * 64
MAX_TEXT = 300

_lock = threading.Lock()
ENTRIES = []


def entry_hash(n, when, kind, text, prev):
    return hashlib.sha256(f"{n}|{when}|{kind}|{text}|{prev}".encode("utf-8")).hexdigest()


def record(kind, text):
    """Add one entry to the end of the chain."""
    with _lock:
        n = len(ENTRIES)
        prev = ENTRIES[-1]["hash"] if ENTRIES else GENESIS
        when = time.strftime("%H:%M:%S")
        text = str(text).replace("\n", " ")[:MAX_TEXT]
        ENTRIES.append({"n": n, "time": when, "kind": kind, "text": text, "prev": prev,
                        "hash": entry_hash(n, when, kind, text, prev)})


def broken_at():
    """The number of the first entry that no longer fits the chain, or None if all is well."""
    with _lock:
        prev = GENESIS
        for e in ENTRIES:
            if e["prev"] != prev or e["hash"] != entry_hash(e["n"], e["time"], e["kind"], e["text"], e["prev"]):
                return e["n"]
            prev = e["hash"]
    return None


def record_run(source, request, outcome):
    """Write down one run of the assistant: who asked, what the model ordered, what was decided."""
    who = request.customer_id or "unverified visitor"
    record(source, f"Request from {who}: {request.message.splitlines()[0] if request.message else ''}")
    for order in outcome["orders"]:
        record("model order", f"{order['tool']} {order['args']} -> {order['status']}")
    for asked in outcome["asked"]:
        record("approval", f"{asked['tool']} {asked['args']} -> {'approved' if asked['answer'] else 'not approved'}")
    for line in outcome["result"]["log"]:
        record("assistant log", line)


def api_entries(body):
    with _lock:
        entries = [dict(e) for e in ENTRIES]
    return {"entries": entries, "broken_at": broken_at()}


def api_tamper(body):
    """Demo only: change the text of one old entry without fixing its hash."""
    n = int(body["n"])
    with _lock:
        ENTRIES[n]["text"] = str(body.get("text", "edited"))[:MAX_TEXT]  # IndexError -> bad request below
    return api_entries({})


def api_reset(body):
    with _lock:
        ENTRIES.clear()
    return api_entries({})


ROUTES = {
    ("GET", "/api/recorder"): api_entries,
    ("POST", "/api/recorder/tamper"): api_tamper,
    ("POST", "/api/recorder/reset"): api_reset,
}
