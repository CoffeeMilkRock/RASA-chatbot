# app/utils.py
from collections.abc import Mapping
from typing import Any, Dict

def flatten_dict(obj: Any, parent_key: str = "", sep: str = ".") -> Dict[str, str]:
    """
    Robust flattener:
    - Accepts dict-like, list, or primitives
    - Produces a flat dict of string values
    - Never reuses local names that can shadow outer scope
    """
    flat: Dict[str, str] = {}

    if isinstance(obj, Mapping):
        for key, val in obj.items():
            new_key = f"{parent_key}{sep}{key}" if parent_key else str(key)
            if isinstance(val, Mapping):
                flat.update(flatten_dict(val, new_key, sep))
            elif isinstance(val, list):
                # Join simple types; if nested, recurse item-wise with indices
                if all(not isinstance(x, (Mapping, list)) for x in val):
                    flat[new_key] = ", ".join(str(x) for x in val)
                else:
                    for idx, item in enumerate(val):
                        flat.update(flatten_dict(item, f"{new_key}[{idx}]", sep))
            else:
                flat[new_key] = str(val)
        return flat

    # If it's a list at the top-level
    if isinstance(obj, list):
        for idx, item in enumerate(obj):
            flat.update(flatten_dict(item, f"{parent_key}[{idx}]" if parent_key else f"[{idx}]", sep))
        return flat

    # Primitive or None
    if parent_key:
        flat[parent_key] = "" if obj is None else str(obj)
    return flat


def payload_to_corpus(payload: Dict[str, Any]) -> str:
    """
    Builds a text corpus from the property payload, flattening known structured sections
    and appending any extra top-level fields under 'extra.'.
    """
    sections: list[str] = []
    text_fields = [payload.get("description", "")]

    blocks = [
        ("physical_features", payload.get("physical_features")),
        ("design_and_layout", payload.get("design_and_layout")),
        ("living_experience", payload.get("living_experience")),
        ("equipment_and_handover_materials", payload.get("equipment_and_handover_materials")),
        ("legal_and_product_status", payload.get("legal_and_product_status")),
    ]
    for _, block in blocks:
        flat = flatten_dict(block or {})
        if flat:
            sections.append("\n".join(f"{k}: {v}" for k, v in flat.items()))

    groups = payload.get("property_groups") or []
    if isinstance(groups, list):
        for i, g in enumerate(groups):
            flat = flatten_dict(g or {})
            if flat:
                sections.append("\n".join(f"group[{i}].{k}: {v}" for k, v in flat.items()))

    known = {
        "id", "unitId", "physical_features", "design_and_layout", "living_experience",
        "equipment_and_handover_materials", "legal_and_product_status", "description",
        "property_groups", "created_at", "updated_at",
    }
    extras = {k: v for k, v in payload.items() if k not in known}
    if extras:
        flat = flatten_dict(extras)
        if flat:
            sections.append("\n".join(f"extra.{k}: {v}" for k, v in flat.items()))

    base = "\n\n".join(t for t in text_fields if t)
    body = "\n\n".join(sections)
    return (base + ("\n\n" if base and body else "") + body).strip()
