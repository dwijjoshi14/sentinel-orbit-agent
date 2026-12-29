# Sentinel Orbit Query Reference

All queries used by Sentinel, documented with explanations and example responses.
All queries use the REST API format: `POST https://gitlab.com/api/v4/orbit/query`

Replace `<group_path>`, `<project_path>`, `<file_path>` with your actual values.

---

## Query 0: Schema verification

**Purpose:** Confirm Orbit is enabled and available node types match expectations.

```bash
curl --header "Authorization: Bearer <token>" \
  "https://gitlab.com/api/v4/orbit/schema"
```

Expected: JSON object with 24 node type definitions across 6 domains.

---

## Query 1: Locate changed file in Orbit graph

**Purpose:** Get the Orbit `File` node ID for a given file path, anchoring the blast-radius traversal.

```json
{
  "query": {
    "query_type": "traversal",
    "node": {
      "id": "f",
      "entity": "File",
      "columns": ["id", "path", "name", "language", "extension"],
      "filters": {
        "path": {"op": "eq", "value": "app/services/payment_processor.rb"},
        "project_full_path": {"op": "starts_with", "value": "my-org/"}
      }
    },
    "limit": 10
  },
  "format": "raw"
}
```

**Why this filter:** `path` eq gives Orbit a selective anchor. `project_full_path` starts_with scopes to the group, satisfying selectivity requirements and preventing cross-group leakage.

---

## Query 2: Find downstream imports (blast radius)

**Purpose:** Find every cross-project import that references the changed file, revealing the downstream blast radius.

```json
{
  "query": {
    "query_type": "traversal",
    "node": {
      "id": "i",
      "entity": "ImportedSymbol",
      "columns": ["id", "file_path", "import_path", "identifier_name", "import_type"],
      "filters": {
        "import_path": {"op": "contains", "value": "payment_processor"},
        "project_full_path": {"op": "starts_with", "value": "my-org/"}
      }
    },
    "limit": 50
  },
  "format": "raw"
}
```

**Why `contains` not `eq`:** Import paths vary by language. Ruby: `require_relative '../payment_processor'`. Python: `from services import payment_processor`. Go: `"my-org/billing-worker/internal/payment_processor"`. The `contains` match on the base filename catches the common pattern across languages without per-language logic.

**Grouping:** Results are grouped by `project_full_path` in post-processing. Each unique project that appears here is a downstream consumer.

---

## Query 3: Find changed definitions

**Purpose:** Get function/class/method definitions in the changed file to report impact at symbol level, not just file level.

```json
{
  "query": {
    "query_type": "traversal",
    "node": {
      "id": "d",
      "entity": "Definition",
      "columns": ["id", "fqn", "name", "definition_type", "start_line", "end_line", "file_path"],
      "filters": {
        "file_path": {"op": "eq", "value": "app/services/payment_processor.rb"},
        "project_full_path": {"op": "starts_with", "value": "my-org/"}
      }
    },
    "limit": 30
  },
  "format": "raw"
}
```

**Post-processing:** Results are filtered against MR diff hunk line ranges (start_line/end_line intersection) to narrow to definitions that were actually changed, not just present in the file.

---

## Query 4: Pipeline health for downstream project

**Purpose:** Surface pipeline failure rate for a project that imports the changed code, as a risk signal for the reviewer.

```json
{
  "query": {
    "query_type": "traversal",
    "node": {
      "id": "p",
      "entity": "Pipeline",
      "columns": ["id", "ref", "status", "duration", "failure_reason", "source", "sha"],
      "filters": {
        "project_full_path": {"op": "eq", "value": "my-org/checkout-api"},
        "ref": {"op": "eq", "value": "main"}
      }
    },
    "limit": 20
  },
  "format": "raw"
}
```

**This query is run per downstream project** (capped at top 5 by import count to limit total queries).

**Failure rate calculation:** `failed_count = results.filter(r => r.status === 'failed').length` / `results.length`. Threshold: >15% = elevated risk warning in brief.

---

## Query 5: Open critical/high vulnerabilities

**Purpose:** Surface unresolved security findings in the changed project and downstream consumers.

```json
{
  "query": {
    "query_type": "traversal",
    "node": {
      "id": "v",
      "entity": "Vulnerability",
      "columns": ["id", "title", "severity", "state", "report_type", "resolved_on_default_branch"],
      "filters": {
        "project_full_path": {"op": "starts_with", "value": "my-org/"},
        "state": {"op": "eq", "value": "detected"},
        "severity": {"op": "in", "value": ["critical", "high"]}
      }
    },
    "limit": 20
  },
  "format": "raw"
}
```

**Why only critical/high:** Medium and low findings create noise. Sentinel surfaces what a senior engineer needs to know, not a full security audit. Users who want the full picture can use the Security Analyst Agent.

**`resolved_on_default_branch` filter:** Sentinel only surfaces findings where this is false, meaning they're still live on the default branch.

---

## Query 6: Recent MR authors on changed paths (reviewer suggestions)

**Purpose:** Find users who have been actively merging code into the affected projects, as candidates for suggested reviewers.

```json
{
  "query": {
    "query_type": "traversal",
    "node": {
      "id": "mr",
      "entity": "MergeRequest",
      "columns": ["id", "author_id", "title", "state", "merged_at", "source_branch"],
      "filters": {
        "project_full_path": {"op": "starts_with", "value": "my-org/"},
        "state": {"op": "eq", "value": "merged"}
      }
    },
    "limit": 50
  },
  "format": "raw"
}
```

**Post-processing:** Results are sorted by `merged_at` descending, filtered to the last 90 days, and grouped by `author_id`. The top 3 authors by count become suggested reviewers.

**Note:** A more precise version would join MR author IDs against `MergeRequestDiffFile` nodes to find authors who touched the specific changed files. The current approach uses project-level recency as a proxy, which is simpler and sufficient for most cases.

---

## Query 7: Resolve User details for suggested reviewers

**Purpose:** Turn author IDs from Query 6 into usernames and display names.

```json
{
  "query": {
    "query_type": "traversal",
    "node": {
      "id": "u",
      "entity": "User",
      "columns": ["id", "username", "name", "email", "state"],
      "filters": {
        "id": {"op": "in", "value": ["1234", "5678", "9012"]}
      }
    },
    "limit": 10
  },
  "format": "raw"
}
```

---

## Total Query Budget

For a typical MR with 4 changed files and 3 downstream projects:

| Query | Count | Node Type |
|---|---|---|
| Schema check | 1 | (schema endpoint) |
| File location | 4 | `File` |
| ImportedSymbol | 4 | `ImportedSymbol` |
| Definition | 4 | `Definition` |
| Pipeline | 3 | `Pipeline` |
| Vulnerability | 1 | `Vulnerability` |
| MR authors | 1 | `MergeRequest` |
| User resolution | 1 | `User` |
| **Total** | **19** | five core node types, plus `MergeRequest` and `User` for reviewer lookup |

All queries are zero-rated when run through the GitLab Duo Agent Platform.
