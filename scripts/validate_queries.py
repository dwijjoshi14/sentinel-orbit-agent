#!/usr/bin/env python3
"""
Extract and validate all JSON code blocks from ORBIT_QUERIES.md.
Ensures every query block parses as valid JSON and contains the
required top-level fields for an Orbit traversal query.
"""

import json
import re
import sys


REQUIRED_TRAVERSAL_FIELDS = {"query_type", "node"}
REQUIRED_NODE_FIELDS = {"entity", "columns", "filters"}


def extract_json_blocks(markdown: str) -> list[tuple[int, str]]:
    """Return list of (line_number, json_string) for all ```json blocks."""
    pattern = re.compile(r"```json\n(.*?)```", re.DOTALL)
    results = []
    for match in pattern.finditer(markdown):
        line_num = markdown[: match.start()].count("\n") + 1
        results.append((line_num, match.group(1).strip()))
    return results


def validate_orbit_query(data: dict, line: int) -> list[str]:
    """Validate structure of an Orbit query object."""
    errors = []

    # Handle the case where the JSON is wrapped in a "query" key (REST API format)
    query = data.get("query", data)

    missing = REQUIRED_TRAVERSAL_FIELDS - query.keys()
    if missing:
        errors.append(f"Line {line}: Missing required query fields: {missing}")
        return errors

    if query.get("query_type") != "traversal":
        # Allow non-traversal queries (like schema checks) to pass silently
        return errors

    node = query.get("node", {})
    missing_node = REQUIRED_NODE_FIELDS - node.keys()
    if missing_node:
        errors.append(f"Line {line}: Missing required node fields: {missing_node}")

    if "entity" in node and not isinstance(node["entity"], str):
        errors.append(f"Line {line}: node.entity must be a string")

    if "filters" in node and not isinstance(node["filters"], dict):
        errors.append(f"Line {line}: node.filters must be an object")

    if "limit" in query and not isinstance(query["limit"], int):
        errors.append(f"Line {line}: limit must be an integer")

    return errors


def main(filepath: str) -> bool:
    with open(filepath, "r") as f:
        content = f.read()

    blocks = extract_json_blocks(content)
    if not blocks:
        print(f"No JSON blocks found in {filepath}")
        return True

    print(f"Found {len(blocks)} JSON block(s) in {filepath}")
    all_ok = True

    for line_num, raw_json in blocks:
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as e:
            print(f"FAIL at line {line_num}: JSON parse error — {e}")
            all_ok = False
            continue

        errors = validate_orbit_query(data, line_num)
        if errors:
            for err in errors:
                print(f"FAIL: {err}")
            all_ok = False
        else:
            entity = data.get("query", data).get("node", {}).get("entity", "non-traversal")
            print(f"  OK  line {line_num}: {entity}")

    if all_ok:
        print("\nAll query blocks valid.")
    else:
        print("\nSome query blocks have issues — fix before submitting.")

    return all_ok


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <path/to/ORBIT_QUERIES.md>")
        sys.exit(1)

    ok = main(sys.argv[1])
    sys.exit(0 if ok else 1)
