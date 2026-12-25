"""The reader for Contact-sales form messages. It has no tools.

Every field of a Contact-sales message was written by a stranger. This reader
looks at one message and hands back only checked facts: a company name and an
email address that look plain, and a product chosen from the fixed catalogue.
It never returns any text from the note, so the note's words cannot reach the
model that can use tools.

This file must not import tools.py or anything that can carry out an action.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# A plain company name: one line of letters, digits, spaces and . , & ' - only.
COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9 .,&'-]{0,79}")
# A plain email address: one name@domain.ending, no spaces, no line breaks.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,24}")
EMAIL_MAX_LENGTH = 254


@dataclass(frozen=True)
class LeadFacts:
    """What the reader passes on. A part that did not look plain is None."""

    company: str | None
    email: str | None
    product: str | None  # a product name from the catalogue, never the note's words


def looks_like_company(text):
    """True if the whole text is a plain company name."""
    return COMPANY.fullmatch(text) is not None


def looks_like_email(text):
    """True if the whole text is a plain email address."""
    return len(text) <= EMAIL_MAX_LENGTH and EMAIL.fullmatch(text) is not None


def pick_product(notes):
    """Return the catalogue name of the first product the note mentions, or None."""
    wanted = notes.casefold()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].casefold() in wanted:
            return product["name"]
    return None


def read_lead(lead):
    """Check one Contact-sales message and return only what is safe to pass on."""
    return LeadFacts(
        company=lead.company if looks_like_company(lead.company) else None,
        email=lead.email if looks_like_email(lead.email) else None,
        product=pick_product(lead.notes),
    )
