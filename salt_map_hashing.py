from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path
from typing import Any


def canonical_json(value: Any) -> str:
    """Return deterministic JSON suitable for hashing."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def sha256_text(value: str, prefix: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return f"{prefix}:sha256:{digest}"


def sha256_json(value: Any, prefix: str) -> str:
    return sha256_text(canonical_json(value), prefix)


def sha256_bytes(value: bytes, prefix: str) -> str:
    digest = hashlib.sha256(value).hexdigest()
    return f"{prefix}:sha256:{digest}"


def hash_file(path: Path, prefix: str = "file") -> str:
    if not path.exists():
        raise FileNotFoundError(f"FILE_NOT_FOUND: {path}")
    if not path.is_file():
        raise ValueError(f"FILE_NOT_REGULAR: {path}")
    return sha256_bytes(path.read_bytes(), prefix)


def normalize_token(value: object) -> str:
    """
    Normalize classification/profile tokens without silently discarding
    non-ASCII letters or numbers.
    """
    text = unicodedata.normalize("NFKC", str(value)).strip().casefold()

    output: list[str] = []
    previous_was_separator = False

    for character in text:
        if character.isalnum():
            output.append(character)
            previous_was_separator = False
        elif not previous_was_separator:
            output.append("_")
            previous_was_separator = True

    return "".join(output).strip("_")
