from collections.abc import Sequence
from typing import Any
import json
import hashlib
import xxhash

from app.core import get_settings

s = get_settings()


def gen_hash_string(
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


def _uppercase_unicode_escapes(s: str) -> str:
    """Uppercase unicode escape characters to match pyspark to_json method."""
    out, i, n = [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch == "\\" and i + 1 < n:
            nxt = s[i + 1]
            if nxt == "u":
                out.append("\\u" + s[i + 2 : i + 6].upper())
                i += 6
                continue
            out.append(ch + nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def spark_to_json(record: dict, columns: list[str]) -> str:
    """Convert a python dict into a json string with the same formatting as the sprak to_json function."""
    obj = {c: (None if record.get(c) is None else str(record[c])) for c in columns}
    hash_input = json.dumps(obj, separators=(",", ":"), ensure_ascii=False)

    print("Hash Input:", hash_input)
    return _uppercase_unicode_escapes(hash_input)


def hash_string_xxhash64(value: str) -> int:
    """Produces a hashed value for the input string aligned to the xxhash64 spark implementaton."""
    return int.from_bytes(
        xxhash.xxh64_digest(value.encode("utf-8"), seed=s.SPARK_XXHASH64_SEED),
        "big",
        signed=True,
    )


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
    return hash_string_sha256(gen_hash_string(values))
