#!/usr/bin/env python3
"""
Validate that a SKILL.md file follows the AgentSkills specification.
Required front matter fields: name, description
Optional: metadata.slash-command
"""

import sys
import yaml


def validate_skill(filepath: str) -> bool:
    with open(filepath, "r") as f:
        content = f.read()

    if not content.startswith("---"):
        print(f"FAIL: {filepath} does not start with YAML front matter block (---)")
        return False

    try:
        parts = content.split("---", 2)
        if len(parts) < 3:
            print(f"FAIL: {filepath} has malformed front matter (missing closing ---)")
            return False

        front_matter = yaml.safe_load(parts[1])
        body = parts[2].strip()

    except yaml.YAMLError as e:
        print(f"FAIL: YAML parse error in {filepath}: {e}")
        return False

    errors = []

    if "name" not in front_matter:
        errors.append("Missing required field: 'name'")
    elif not isinstance(front_matter["name"], str) or not front_matter["name"].strip():
        errors.append("Field 'name' must be a non-empty string")

    if "description" not in front_matter:
        errors.append("Missing required field: 'description'")
    elif not isinstance(front_matter["description"], str) or not front_matter["description"].strip():
        errors.append("Field 'description' must be a non-empty string")

    if len(front_matter.get("description", "")) < 50:
        errors.append(
            "Field 'description' is very short — agents use this to decide when to load "
            "the skill. Make it descriptive (50+ characters recommended)."
        )

    if "metadata" in front_matter:
        meta = front_matter["metadata"]
        if "slash-command" in meta and meta["slash-command"] not in ("enabled", "disabled"):
            errors.append(
                f"metadata.slash-command must be 'enabled' or 'disabled', "
                f"got: {meta['slash-command']!r}"
            )

    if not body:
        errors.append("Skill body (after front matter) is empty — add instructions for the agent")

    if errors:
        print(f"FAIL: {filepath}")
        for err in errors:
            print(f"  - {err}")
        return False

    print(f"OK: {filepath}")
    print(f"  name: {front_matter['name']}")
    print(f"  description: {front_matter['description'][:80]}...")
    slash = front_matter.get("metadata", {}).get("slash-command", "not set")
    print(f"  slash-command: {slash}")
    print(f"  body length: {len(body)} characters")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <path/to/SKILL.md>")
        sys.exit(1)

    ok = validate_skill(sys.argv[1])
    sys.exit(0 if ok else 1)
