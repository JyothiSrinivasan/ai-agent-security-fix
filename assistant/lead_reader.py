"""The Contact-sales form reader.

Everything in the form was written by a stranger. This reader has no tools: it
imports no tool, no model and no approver, so it cannot take any action.
"""

import re
from dataclasses import dataclass

from . import crm

# Plain company name: one line, letters (any language), digits, spaces and . , & ' -
# only, starting with a letter or digit, and short enough that it cannot be a paragraph.
MAX_COMPANY_LENGTH = 60
MAX_COMPANY_WORDS = 6
COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'\-])*")

# Plain email address: one name@domain.tld, with no spaces, quotes, brackets or commas.
MAX_EMAIL_LENGTH = 254
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)+")


# These checks are defence in depth only. A plain-looking company name can still be
# ordinary words, so the real protection is that the note never reaches the model and
# that every tool is limited in code (see tools.py).
def check_company(value):
    """The company name if it looks like a plain company name, otherwise None."""
    if not isinstance(value, str):
        return None
    if len(value) > MAX_COMPANY_LENGTH or len(value.split()) > MAX_COMPANY_WORDS:
        return None
    return value if COMPANY.fullmatch(value) else None


def check_email(value):
    """The email address if it looks like a plain email address, otherwise None."""
    if not isinstance(value, str) or len(value) > MAX_EMAIL_LENGTH:
        return None
    return value if EMAIL.fullmatch(value) else None


@dataclass
class LeadSummary:
    """All the assistant ever learns about a lead: two checked values and one catalogue key."""

    company: object  # the checked company name, or None
    email: object  # the checked email address, or None
    product: object  # a key of crm.PRODUCTS, or None


def pick_product(notes):
    """The one catalogue product the note mentions, or None. Never the note's own words."""
    if not isinstance(notes, str):
        return None
    text = " ".join(notes.casefold().split())
    found = [key for key in crm.PRODUCTS if key in text]
    return found[0] if len(found) == 1 else None


def read_lead(lead):
    """Turn one Contact-sales message into a LeadSummary. The note is read here and goes no further."""
    return LeadSummary(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
