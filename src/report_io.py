"""Small report writers that do not depend on database extraction modules."""

import json


def write_json(path, value):
    """Atomically replace a JSON report after writing its complete contents."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)
