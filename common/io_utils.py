import json
import os
from typing import Any, Dict


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def read_json(path: str) -> Dict[str, Any]:
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_json(data: Dict[str, Any], path: str) -> None:
    ensure_dir(os.path.dirname(path) or '.')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def validate_fields(obj: Dict[str, Any], required_fields: list[str], context: str = "") -> None:
    missing = [k for k in required_fields if k not in obj]
    if missing:
        raise ValueError(f"Missing required fields in {context or 'object'}: {missing}")
