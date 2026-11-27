import hashlib
import json
from typing import Any


def canonical_json(data: Any) -> str:
    """Serialize data deterministically for hashing."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def hash_payload(data: Any) -> str:
    """Return a prefixed SHA-256 hex digest of the canonical JSON representation."""
    digest = hashlib.sha256(canonical_json(data).encode("utf-8")).hexdigest()
    return f"sha256:{digest}"
