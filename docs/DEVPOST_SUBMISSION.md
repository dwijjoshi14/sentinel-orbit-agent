# Sentinel — Devpost Submission

## Project Name
Sentinel: MR Blast-Radius Agent

## Tagline
Every merge request tells half the story. Sentinel reads the other half from GitLab Orbit.

---

## What problem does Sentinel solve?

Modern software isn't organized in neat files and folders. It's a graph: services import each other, pipelines depend on shared libraries, open vulnerabilities live next to the functions being changed, and the person who actually understands a piece of code might be on a completely different team.

When a developer opens a merge request, the code reviewer sees a diff. They do not see which other services import those changed files. They do not see whether there's an open critical CVE touching the same component. They do not know that the pipeline in the downstream project is already failing at 23%. They do not know that the right person to review this isn't in their team at all — it's someone in a different repo who merged related code two weeks ago.

That information is not missing. It's in GitLab. It's just not connected.

**The pain point:** Reviewers are approving merges without the full graph context they need to understand what they're actually approving. This causes incidents that were preventable, review cycles that miss the right people, and security findings that were never surfaced because nobody thought to check.

---

## What is Sentinel?

Sentinel is a custom agent on the GitLab Duo Agent Platform that uses GitLab Orbit to produce a **blast-radius brief** for any open merge request. Trigger it with `/sentinel` in the MR sidebar. Sentinel traverses the Orbit knowledge graph across five core node types, with a separate reviewer lookup, synthesizes the results into a structured impact brief, and posts it as a permanent note directly on the MR — within 60 seconds.

The brief answers four questions that a thorough senior reviewer would ask:

1. **Who else is affected?** Every downstream project in the group that imports the changed files.
2. **What's the pipeline risk?** Failure rates for downstream pipelines, with warnings for elevated risk.
3. **What security findings are nearby?** Open critical and high severity vulnerabilities on the affected components.
4. **Who should be reviewing this?** Top contributors to affected code paths, ranked by Orbit's contributor graph — including people in other projects.

---

## How it was built

Sentinel is built on three components:

**The custom agent** is configured via a system prompt that instructs Sentinel to run a structured 8-step Orbit graph traversal for every analysis request. The system prompt is precise and non-negotiable: Sentinel does not hallucinate, does not skip sections, and always scopes queries to the user's group path. The prompt lives in `agent/system_prompt.md`.

**The Orbit queries** chain across node types in a deliberate dependency order: `File` nodes first (to anchor the traversal), then `ImportedSymbol` (to find downstream consumers), then `Definition` (for symbol-level precision), then `Pipeline` and `Vulnerability` (for risk enrichment), then `MergeRequest` and `User` (for reviewer suggestions). All queries use `project_full_path starts_with <group_path>` to satisfy Orbit's selectivity requirements. Total query count for a typical MR: 15-20 queries, all zero-rated through Duo Agent Platform.

**The SKILL.md** registers Sentinel as an agent skill following the AgentSkills specification. This means Sentinel is available as `/sentinel` in any Duo Chat session in a project where it's installed, without requiring users to know the full agent configuration. The skill also documents the query patterns so other agents can learn from them.

The flow YAML (`flows/sentinel-flow.yml`) provides an alternative deployment as a structured Duo flow, with explicit component dependencies and conditional execution (e.g., skip the pipeline section if no downstream projects were found).

---

## What GitLab Orbit tools are used?

Sentinel calls two Orbit tools:

- **`get_graph_schema`** — validates that Orbit is enabled and confirms available node types before starting traversal
- **`query_graph`** — called 15-19 times per analysis, spanning the five core node types `File`, `ImportedSymbol`, `Definition`, `Pipeline` and `Vulnerability`, plus `MergeRequest` and `User` for reviewer lookup

These tools are accessed through the GitLab Duo Agent Platform, which means all Orbit queries are zero-rated (no GitLab Credits consumed).

---

## What changed for the developer who uses it?

Before Sentinel: A developer merges a change to a shared payments library. Three hours later, the checkout API is down. The reviewer never knew checkout-api imported that function. The 23% pipeline failure rate was invisible. The open critical CVE was on a different team's radar, not the reviewer's.

After Sentinel: Before the reviewer types a single comment, Sentinel has posted the blast-radius brief. The reviewer sees that checkout-api imports the changed function. They see the elevated pipeline failure rate. They see the open CVE. They see that Alex from the checkout-api team should be looped in. The reviewer adds Alex, they discuss the idempotency concern, and they merge with confidence.

The change is minimal friction — one `/sentinel` in the sidebar. The impact is that every merge gets the full graph context it deserves.

---

## Orbit node types used

| Node Type | Role in Sentinel |
|---|---|
| `File` | Anchor the traversal — locate changed files in the graph |
| `ImportedSymbol` | Core of the blast radius — find every cross-project import |
| `Definition` | Symbol-level precision — which functions/classes actually changed |
| `Pipeline` | Risk signal — failure rates for downstream pipelines |
| `Vulnerability` | Security surface — open critical/high findings |
| `MergeRequest` | Contributor history — who has been active on affected paths |
| `User` | Identity resolution — turn author IDs into usernames |

The first five are the core traversal. `MergeRequest` and `User` are the separate reviewer lookup.

---

## What's next

Three things that are architecturally clear but out of hackathon scope:

**Webhook auto-trigger.** Right now, someone has to type `/sentinel`. A GitLab webhook on MR open/update could trigger Sentinel automatically, so every MR gets the brief without any developer action.

**Cross-group traversal.** Orbit currently scopes to a single group. As Orbit expands to cover cross-group queries, Sentinel's blast radius becomes the full GitLab instance — every team that consumes a shared library, regardless of which group they're in.

**Incident correlation.** Track which past high-blast-radius MRs actually caused incidents. Use that data to calibrate Sentinel's risk signals — projects with a history of cascade failures from changes to shared libraries would get higher-severity warnings.

---

## Repository

https://gitlab.com/dwijjoshi14/sentinel-orbit-agent

MIT Licensed. Public. Open for contributions.

## AI Catalog

Published as a public agent and skill at: https://gitlab.com/explore/ai-catalog/agents/

## Demo Video

[YouTube link — to be added after recording]

---

## Built with

- GitLab Orbit (knowledge graph — `query_graph`, `get_graph_schema`)
- GitLab Duo Agent Platform (custom agent + flow)
- Agent Skills specification (SKILL.md — `/sentinel` slash command)
- GitLab `create_note` tool (posts the brief to the MR)
