---
name: sentinel
description: Run a full Orbit-powered blast-radius analysis on the current merge request. Traverses GitLab Orbit's knowledge graph across changed files, downstream imports, security findings, and contributor history to produce a structured impact brief posted directly to the MR. Use this when reviewing any non-trivial MR that changes shared code or interfaces.
metadata:
  slash-command: enabled
---

# Sentinel Skill — MR Blast-Radius Analysis via GitLab Orbit

## What This Skill Does

When you run `/sentinel` on a merge request, this skill instructs the agent to:

1. Query GitLab Orbit for every downstream project that imports the changed files
2. Surface open critical and high severity vulnerabilities on affected components
3. Identify the real owners of the changed code by contributor graph
4. Estimate pipeline exposure across downstream projects
5. Post a structured impact brief as an MR note

The brief answers the questions a thorough senior reviewer would ask — before they have time to ask them.

## When to Use This Skill

Use Sentinel on any MR that:
- Changes a shared library, utility, or service interface
- Modifies a file that is imported by projects outside the current repo
- Touches code that has open security findings
- Is complex enough that the right reviewer isn't obvious

For trivial MRs (docs, config, isolated feature work with no external consumers), Sentinel will return a brief with zero blast radius, which is still useful confirmation.

## Prerequisites

- Orbit must be enabled on the top-level group ([enable Orbit](https://docs.gitlab.com/orbit/remote/getting-started/))
- GitLab Duo Agent Platform must be active for your project
- The Sentinel custom agent must be enabled in the project (see the [Sentinel repo](https://gitlab.com/dwijjoshi14/sentinel-orbit-agent) for setup)

## How to Invoke

### From the MR sidebar (recommended)

```
/sentinel
```

Sentinel infers the group path from your current project. If your group is nested, you may need to provide it:

```
/sentinel group=my-org/my-subgroup
```

### From GitLab Duo Chat (explicit)

```
Run a Sentinel blast-radius analysis on MR !247 in my-org/payments-core.
```

### With custom scope

```
/sentinel scope=security-only
```

Supported scopes: `full` (default), `security-only`, `blast-radius-only`, `reviewers-only`

## What to Expect

Sentinel typically completes in 30-60 seconds depending on group size. It runs 6-10 Orbit queries in sequence and posts the brief as a structured MR note. You will see a "Sentinel is analyzing..." status in the agent panel during traversal.

The brief is permanent — it stays on the MR as a note even after the conversation ends.

## Query Reference

Sentinel uses the following Orbit node types. All queries are scoped to your group path.

| Node Type | Purpose |
|---|---|
| `File` | Locate changed files in the Orbit graph |
| `ImportedSymbol` | Find cross-project references to changed files |
| `Definition` | Identify which functions and classes were changed |
| `Pipeline` | Surface pipeline health of downstream projects |
| `Vulnerability` | Find open critical/high findings on affected components |
The five rows above are the core traversal. Reviewer suggestions use a separate
lookup: `MergeRequest` nodes for contributor history, resolved through `User`
nodes. No query uses `Project` nodes; downstream names come from
`project_full_path` on the results.

## Output Format

The brief is posted as a Markdown note with four sections:

- **Downstream Blast Radius** — projects and files that import changed code
- **Pipeline Exposure** — failure rates and last run status for affected pipelines
- **Security Surface** — open critical/high findings touching this MR
- **Suggested Reviewers** — top contributors to affected code paths

Each section states "None found" explicitly if data is absent. No hallucination.

## Limitations

- Orbit indexes are updated periodically. Very recent file additions may not appear in the graph yet.
- Results are scoped to the group Orbit is enabled on. Cross-group imports outside that group are not surfaced.
- Orbit is a Premium/Ultimate feature. This skill requires that tier.
- Security findings surface what Orbit has indexed from prior scans. It does not trigger new scans.

## Troubleshooting

**"Orbit is not enabled on this group"** — Go to GitLab > left sidebar > Orbit > Configuration and enable it for your top-level group.

**"No File nodes found for changed paths"** — The files may be newly added (not yet indexed) or the group path provided does not match.

**Empty blast radius on a shared library** — Your downstream consumers may live in a different group not covered by this Orbit instance. Consider enabling Orbit on the parent group.

## Example Interaction

```
You: /sentinel

Sentinel: Running blast-radius analysis on MR !247...
  ✓ Schema verified (five core node types available)
  ✓ 4 changed files located in Orbit graph
  ✓ 23 downstream import references found across 3 projects
  ✓ Pipeline data retrieved for 3 projects
  ✓ 2 open critical findings surfaced
  ✓ Contributor graph queried (top 3 reviewers identified)
  ✓ Impact brief posted to MR as note

The brief is now on your MR. checkout-api and billing-worker both import 
from the changed files, and checkout-api has a 23% pipeline failure rate 
right now — worth a look before merging.
```
