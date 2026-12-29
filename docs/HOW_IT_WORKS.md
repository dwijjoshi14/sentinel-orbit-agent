# How Sentinel Works — Technical Deep Dive

## Overview

Sentinel performs a structured multi-hop traversal of the GitLab Orbit knowledge graph, chaining queries across five core node types, plus a reviewer lookup, in a deliberate dependency order. This document walks through each step, explains the graph traversal strategy, and documents the design decisions made along the way.

---

## Why Orbit, and Why Now

GitLab Orbit is the first time the GitLab SDLC graph has been queryable as a first-class API. Before Orbit, getting the answers Sentinel provides would require:

- GitLab REST API calls to list MR file diffs
- GraphQL queries against the dependency graph (not available for most projects)
- Manual cross-repo grep to find downstream consumers
- Separate security dashboard traversal
- Manual contributor history mining

Each of these is possible in isolation. None of them are connected. Orbit connects them. Sentinel is the agent that puts those connections to work at review time.

---

## Graph Traversal Strategy

Sentinel uses a layered traversal approach. Each layer builds on the results of the previous one, creating a dependency chain that avoids redundant queries and keeps the total query count manageable.

```
Layer 0: Schema verification
    │
Layer 1: MR context + changed file paths (source nodes)
    │
Layer 2: File nodes in Orbit (anchor to the graph)
    │
Layer 3: ImportedSymbol + Definition nodes (blast radius expansion)
    │
Layer 4: Pipeline + Vulnerability + User nodes (risk enrichment)
    │
Layer 5: Synthesis + create_note (output)
```

The critical insight is that **ImportedSymbol nodes are the edges that connect the blast radius**. A file in `payments-core` that is referenced via an `ImportedSymbol` in `checkout-api` represents a real dependency — not an inferred one, not a regex match, but a graph edge that Orbit built from actual source analysis. This is what makes Sentinel's blast radius trustworthy.

---

## Query-by-Query Breakdown

### Query 1: `get_graph_schema`

Validates that Orbit is enabled and returns available node types. This is a safety gate — if Orbit is not available, Sentinel stops and tells the user why rather than producing an empty or misleading brief.

Expected response: list of 24 node type names across 6 domains.

### Queries 2-N: `File` traversal (one per changed file)

For each file path in the MR diff, Sentinel locates the corresponding `File` node in Orbit. The filter uses `path` (exact match on the file path) and `project_full_path` (starts_with the group path) to satisfy Orbit's selectivity requirements.

Key design decision: Sentinel queries files one at a time rather than batching. This is intentional — Orbit's selectivity validation requires at least one specific filter per query, and batching multiple paths in an `in` filter can trip that requirement for large file sets. One query per file is more reliable.

### ImportedSymbol traversal

This is the core of the blast radius. For each changed file, Sentinel queries `ImportedSymbol` nodes where `import_path` contains the filename. `ImportedSymbol` nodes exist in the *importing* project — they represent "this file, in this project, imports that symbol from that path."

The result set groups naturally by project: all the imports in `checkout-api` that reference `payments/processor.rb` cluster together. Sentinel groups them by `project_full_path` to produce the downstream project list.

Design note: Sentinel uses `contains` rather than `eq` on `import_path` because import paths vary by language convention. Ruby uses `require_relative`, Python uses `from x import y`, Go uses full module paths. The `contains` match on the filename (not full path) catches the common cases across languages.

### Definition traversal

Definitions give Sentinel more precision than files alone. If a file changed but only one method changed, Sentinel can report "12 references to `PaymentProcessor.charge()` found" rather than "12 references to `payments/processor.rb`." This distinction matters — a change to a private internal helper has lower blast radius than a change to a public interface.

The `fqn` (fully qualified name) field on Definition nodes is used as the cross-reference key.

### Pipeline traversal (per downstream project)

For each downstream project found in the ImportedSymbol query, Sentinel fetches the 20 most recent Pipeline records. It calculates a simple failure rate from the status distribution: `failed_count / total_count`. This is a leading indicator — a project with 23% recent pipeline failures is higher risk to accept a new dependency change into than a project with 0%.

Sentinel flags any project over 15% failure rate with a warning in the brief.

### Vulnerability traversal

Sentinel queries the parent project and all downstream projects for open `Vulnerability` nodes with severity `critical` or `high`. The `resolved_on_default_branch` field is checked — Sentinel only surfaces vulnerabilities that are still open on the default branch, not ones that have been resolved downstream.

This section directly answers the question: "is there an open CVE that this change might interact with?" The answer is usually no, but when it's yes, it's important to know before merge.

### User traversal (reviewer suggestions)

Sentinel queries `MergeRequest` nodes for recently merged MRs touching the same file paths. The author IDs are counted and ranked. The top 3 are surfaced as suggested reviewers.

This is meaningfully different from GitLab's built-in reviewer suggestion, which is typically based on file ownership rules and CODEOWNERS. Sentinel's suggestion is based on who has actually been merging code into these paths recently — including across projects in the same group.

---

## The `create_note` Call

After all queries complete, Sentinel formats the brief and calls `create_note` with the MR's project path and IID as identifiers. The note is posted as a system-formatted Markdown comment.

The note is permanent. Even if the Duo agent session ends, the brief stays on the MR. This is by design — the brief is a review artifact, not a chat response.

---

## Selectivity and Query Design

Orbit enforces a selectivity requirement: every traversal query must include at least one specific filter (equality or starts_with on an indexed field). This prevents full-table-scan queries that would overload the graph engine on large groups.

Sentinel satisfies this by always including `project_full_path` with `starts_with: <group_path>/` on every query. This scopes all queries to the user's group and satisfies the selectivity requirement even when other filters are broad (like `severity in ['critical', 'high']`).

---

## What Sentinel Does Not Do

It's worth being explicit about the scope boundaries.

Sentinel does **not**:
- Read file contents and suggest code changes (that's the Developer Flow's job)
- Run new security scans (that's the Security Analyst Agent's job)
- Approve or reject the MR (that's the reviewer's job)
- Replace the code review (Sentinel is a pre-review artifact, not the review itself)

Sentinel is a context layer. It answers "what does this MR actually touch?" so that the humans doing the review can answer "is this safe to merge?"

---

## Performance Characteristics

For a typical MR with 3-5 changed files in a mid-sized group (50-100 projects):

| Phase | Queries | Typical Time |
|---|---|---|
| Schema + files | 1 + N files | 2-5s |
| ImportedSymbol | N files | 5-15s |
| Definitions | N files | 5-10s |
| Pipelines | M downstream projects | 10-20s |
| Vulnerabilities | 1-2 | 3-8s |
| Users | 1 | 3-5s |
| Note creation | 1 | 2-3s |
| **Total** | **8-15** | **30-60s** |

For large groups with many downstream consumers, Sentinel caps each query at 50 results and caps downstream pipeline queries at the top 5 projects by import count. This keeps total time under 90 seconds in worst case.

---

## Future Work

These are left as enhancements beyond the hackathon scope:

- **MR-scoped diff parsing**: Rather than querying all definitions in changed files, parse the actual diff to identify only changed line ranges and filter Definition results to those ranges.
- **Cross-group traversal**: Orbit currently scopes to a single group. As Orbit expands to support cross-group queries, Sentinel could surface consumers in other groups.
- **Historical impact correlation**: Track which past MRs with high blast radius actually caused incidents, and use that to calibrate the risk signal.
- **Webhook trigger**: Auto-run Sentinel on every MR open/update via GitLab webhooks, without requiring manual trigger.
