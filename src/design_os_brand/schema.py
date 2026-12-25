"""A small JSON Schema checker for the keywords the brand record uses. Any other keyword is an error."""
import math
import re

TYPES = {"object": dict, "array": list, "string": str, "boolean": bool}
NOTES = {"$schema", "$id", "title", "description", "$defs"}
KNOWN = NOTES | {
    "$ref", "type", "const", "enum", "pattern", "required", "properties", "additionalProperties",
    "items", "minItems", "maxItems", "minimum", "maximum", "exclusiveMinimum",
}


class SchemaError(Exception):
    """The schema itself uses something this checker does not know."""


def unsupported_keywords(schema):
    found = [key for key in schema if key not in KNOWN]
    if isinstance(schema.get("type"), str) and schema["type"] not in {*TYPES, "number", "integer"}:
        found.append(f"type {schema['type']}")
    for group in ("properties", "$defs"):
        for child in schema.get(group, {}).values():
            found += unsupported_keywords(child)
    if isinstance(schema.get("items"), dict):
        found += unsupported_keywords(schema["items"])
    return found


def check(schema, value):
    """Return problems as `/path: reason`, in reading order."""
    unknown = unsupported_keywords(schema)
    if unknown:
        raise SchemaError("schema uses unknown keywords: " + ", ".join(unknown))
    return list(_walk(schema, schema, value, ""))


def _is_number(value):
    """JSON as Python reads it may hold NaN and Infinity. Every comparison with NaN is false, so it would pass each limit."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _walk(root, node, value, path):
    if "$ref" in node:
        name = node["$ref"].removeprefix("#/$defs/")
        yield from _walk(root, root["$defs"][name], value, path)
        return
    here = path or "/"
    kind = node.get("type")
    if kind in ("number", "integer"):
        if not _is_number(value) or (kind == "integer" and value != int(value)):
            yield f"{here}: must be {'a' if kind == 'number' else 'a whole'} number"
            return
    elif kind and not isinstance(value, TYPES[kind]):
        yield f"{here}: must be {'an' if kind[0] in 'aeiou' else 'a'} {kind}"
        return
    if "const" in node and value != node["const"]:
        yield f"{here}: must be {node['const']!r}"
    if "enum" in node and value not in node["enum"]:
        yield f"{here}: {value!r} is not one of {', '.join(node['enum'])}"
    if "pattern" in node and isinstance(value, str) and not re.search(node["pattern"], value):
        yield f"{here}: " + ("must not be empty" if not value.strip() else f"{value!r} has the wrong form")
    if _is_number(value):
        yield from _range(node, value, here)
    if isinstance(value, dict):
        yield from _object(root, node, value, path)
    if isinstance(value, list):
        yield from _array(root, node, value, path)


def _range(node, value, here):
    if "minimum" in node and value < node["minimum"]:
        yield f"{here}: {value} is below {node['minimum']}"
    if "maximum" in node and value > node["maximum"]:
        yield f"{here}: {value} is above {node['maximum']}"
    if "exclusiveMinimum" in node and value <= node["exclusiveMinimum"]:
        yield f"{here}: {value} must be more than {node['exclusiveMinimum']}"


def _object(root, node, value, path):
    known = node.get("properties", {})
    for name in node.get("required", []):
        if name not in value:
            yield f"{path}/{name}: is missing"
    for name, child in value.items():
        if name in known:
            yield from _walk(root, known[name], child, f"{path}/{name}")
        elif node.get("additionalProperties") is False:
            yield f"{path}/{name}: is not a known field"


def _array(root, node, value, path):
    here = path or "/"
    if len(value) < node.get("minItems", 0):
        yield f"{here}: needs at least {node['minItems']} item(s)"
    if len(value) > node.get("maxItems", len(value)):
        yield f"{here}: has more than {node['maxItems']} items"
    if "items" in node:
        for index, child in enumerate(value):
            yield from _walk(root, node["items"], child, f"{path}/{index}")
