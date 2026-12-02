from collections.abc import Sequence
from typing import Any
import hashlib

from app.core import get_settings

s = get_settings()


def gen_hash_input(
    values: Sequence,
    null_sentinel: str = s.HASH_NULL_SENTINEL,
    sep: str = s.HASH_FIELD_SEPARATOR,
    upper: bool = False,
) -> str:
    """Generate the hash input string for a sequence of values according to hash
    canonicalization standards.

    Values are cleaned by trimming excess whitespace, replacing nulls with the null sentinel,
    and optionally converting to upper case. Values are then joined on the defined separator
    and returned as a string.
    """
    cleaned = []
    for value in values:
        # Trim whitespace
        text = "" if value is None else str(value).strip()

        # Optionally convert to upper case
        if upper:
            text = text.upper()

        cleaned.append(text if text else null_sentinel)

    return sep.join(cleaned)


def hash_string_sha256(input: str) -> str:
    """Return a SHA-256 hash for provided input.

    Input expected to be canonicalized before calling this function.
    """
    return hashlib.sha256(input.encode("utf-8")).hexdigest()


# TODO: see if loads from main database folder can leverage these functions
def hash_values(*values: Any) -> str:
    """Return a SHA-256 hash for one or more values.

    Generates the canonicalized hash input for the provided values and then produces a
    64-character SHA-256 hash.
    """
    return hash_string_sha256(gen_hash_input(values))
