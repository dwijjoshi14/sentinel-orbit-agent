# Sentinel, MR Blast Radius Agent

> **A GitLab Duo agent built on Orbit. It reads the merge request and posts the full impact brief before anyone writes a review comment.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitLab Duo Agent Platform](https://img.shields.io/badge/GitLab%20Duo-Agent%20Platform-orange)](https://docs.gitlab.com/user/duo_agent_platform/)
[![Powered by Orbit](https://img.shields.io/badge/Powered%20by-GitLab%20Orbit-purple)](https://docs.gitlab.com/orbit/)

---

## Live demo

[Run the live panel](https://dwijjoshi14.github.io/demos/sentinel/). It replays the repo's rules on the documented MR !247 sample and on a docs rule test: an event stream, an eight step decision path and an outcome. It does not call GitLab or Orbit. The standalone page is in [`demo/sentinel/`](demo/sentinel/).

Sentinel itself runs as an agent inside the GitLab Duo Agent Platform and needs Orbit on a GitLab Premium or Ultimate group, so it cannot be hosted as a static page or a browser build.

- **In the repo:** the agent system prompt in `agent/system_prompt.md`, the skill in `skills/sentinel/SKILL.md`, the flow configuration in `flows/sentinel-flow.yml`, the Orbit query set in `docs/ORBIT_QUERIES.md` and the documented MR !247 sample in `examples/sample_output.md`. The panel's rules come from those files.
- **The panel:** it replays 8 steps on the documented sample data so the decision path is visible in a browser; the agent itself runs inside GitLab Duo against the live Orbit graph. `examples/sample_output.md` shows the brief format.
- **How to run:** open the browser panel from the link above or from `demo/sentinel/index.html`. The real agent runs inside the GitLab Duo Agent Platform on a Premium or Ultimate group with Orbit; the repo has no standalone run.
- **Where to read it:** GitLab source https://gitlab.com/dwijjoshi14/sentinel-orbit-agent · GitHub mirror https://github.com/dwijjoshi14/sentinel-orbit-agent
- **Story page:** https://dwijjoshi14.github.io/#/work/sentinel · **Portfolio:** https://dwijjoshi14.github.io/

---

## The Problem

A developer opens a merge request that changes `payments/service.rb`. The diff looks clean. The reviewer approves it. The MR merges.

Three hours later, the `checkout-api` service is down. It imported a function from `payments/service.rb`. The pipeline for `billing-worker` is failing. Two open critical CVEs tracked against the changed component were never surfaced. The team that owns `checkout-api` was never looped in.

None of that information was invisible. It was all in GitLab. It just wasn't connected.

**Sentinel connects it.**

---

## What Sentinel Does

Sentinel is a custom agent on the GitLab Duo Agent Platform that uses GitLab Orbit to produce a structured **blast-radius brief** for any open merge request. Trigger it from the MR sidebar with a single prompt. It traverses the live Orbit graph across five core node types (`File`, `ImportedSymbol`, `Definition`, `Pipeline`, `Vulnerability`), with a separate reviewer lookup over recent merge requests, and returns a concise, actionable report covering:

- **Downstream blast radius** — every project in the group that imports the changed files or definitions
- **Real owners** — the actual humans with the most recent merge activity on the affected code paths, not only the file's last committer
- **Pipeline exposure** — which CI/CD pipelines will be triggered and their recent failure rates
- **Security surface** — open vulnerabilities and security findings touching the same components
- **Suggested reviewers** — ranked by Orbit contributor graph, not random assignment

The agent then posts the brief as a structured MR note, creating a permanent artifact that lives with the review.

---

## Architecture

```
Developer triggers @duo /sentinel in MR sidebar
        │
        ▼
Sentinel Agent (GitLab Duo Agent Platform)
        │
        ├── get_graph_schema ──────────────────┐
        │                                      │
        ├── query_graph [File nodes]            │  GitLab Orbit
        ├── query_graph [ImportedSymbol nodes]  │  Knowledge Graph
        ├── query_graph [Definition nodes]      │
        ├── query_graph [Pipeline nodes]        │
        ├── query_graph [Vulnerability nodes]   │
        └── query_graph [User/contributor]  ───┘
                │
                ▼
        Structured Impact Brief
                │
                ▼
        create_note → Posted to MR as formatted comment
```

Orbit provides `query_graph` and `get_graph_schema` tools. Sentinel chains them in a deliberate order: files first, then imports, then definitions, then security, then contributors. Each query scopes to the group path, satisfying Orbit's selectivity requirements. The agent synthesizes results into a brief and calls the `create_note` tool to post it.

---

## Orbit Node Types Used

| Node Type | Why Sentinel Uses It |
|---|---|
| `File` | Identify changed files from MR diff and find them in the graph |
| `ImportedSymbol` | Find every cross-project reference to those files |
| `Definition` | Locate the specific functions and classes changed, not only the file |
| `Pipeline` | Surface pipelines associated with affected projects and their failure history |
| `Vulnerability` | Check open security findings against changed components |

Those five are the traversal. Reviewer suggestions come from a separate lookup over
`MergeRequest` nodes, resolved to people through `User` nodes, documented as queries
6 and 7 in [docs/ORBIT_QUERIES.md](docs/ORBIT_QUERIES.md). Earlier drafts of this
table also listed `Project` and `VulnerabilityOccurrence`; no query in the repo uses
them, so they are gone.

---

## Quick Start

### Prerequisites

- GitLab Premium or Ultimate (Orbit is a Premium+ feature)
- Orbit enabled on your top-level group ([docs](https://docs.gitlab.com/orbit/remote/getting-started/))
- GitLab Duo Agent Platform access
- `glab` CLI installed (optional, for skill installation)

### 1. Install the Sentinel skill (optional but recommended)

```bash
# From your project workspace root
git clone https://gitlab.com/dwijjoshi14/sentinel-orbit-agent.git
cp -r sentinel-orbit-agent/skills/sentinel ./skills/

# Or install via glab if available
glab skills install --global sentinel
```

### 2. Create the custom agent

1. Go to **AI > Agents > New agent** in your GitLab project
2. Set the display name: `Sentinel`
3. Set the description: `Orbit-powered MR blast-radius analysis agent`
4. Paste the system prompt from `agent/system_prompt.md`
5. Enable tools: `query_graph`, `get_graph_schema`, `create_note`, `read_file`, `list_files`
6. Set visibility: **Public**
7. Save and enable in your group

### 3. Use it

Open any merge request. In the GitLab Duo sidebar:

```
/sentinel
```

Or with context:

```
Run Sentinel analysis on this MR. My group path is my-org/my-group.
```

Sentinel will query Orbit and post the impact brief directly to the MR within 30-60 seconds.

---

## Example Output

```
## Sentinel Impact Brief — MR !247: Refactor PaymentProcessor.charge()

**Orbit graph traversal:** five core node types, plus reviewer lookup

---

### Blast Radius

**3 downstream projects import changed files:**
- `my-org/checkout-api` — imports `PaymentProcessor` in 4 files
- `my-org/billing-worker` — imports `PaymentProcessor` in 2 files  
- `my-org/fraud-detection` — imports `charge()` method directly

**12 definition references** to `PaymentProcessor.charge()` found across the group.

---

### Pipeline Exposure

| Project | Pipeline Failure Rate (30d) | Last Run Status |
|---|---|---|
| checkout-api | 23% | failed |
| billing-worker | 8% | passed |
| fraud-detection | 0% | passed |

> ⚠️ checkout-api has an elevated failure rate. Review its pipeline config before merging.

---

### Security Surface

| Finding | Severity | Project | Status |
|---|---|---|---|
| CVE-2025-1234 | Critical | payments-core | Open |
| CWE-89 SQL injection | High | checkout-api | Open |

> 2 open findings touch components affected by this MR.

---

### Suggested Reviewers

1. **@jsmith** — 14 MRs merged to affected files in last 90 days
2. **@alee** — owns checkout-api, 6 relevant MRs
3. **@mchen** — last touched PaymentProcessor 12 days ago

---

*Generated by Sentinel using GitLab Orbit. Queries: File(4), ImportedSymbol(47), Definition(12), Pipeline(3), Vulnerability(2), User(8)*
```

---

## Repository Structure

```
sentinel/
├── README.md                          # This file
├── LICENSE                            # MIT
├── agent/
│   └── system_prompt.md               # Full agent system prompt
├── skills/
│   └── sentinel/
│       └── SKILL.md                   # Agent skill definition
├── flows/
│   └── sentinel-flow.yml              # Flow configuration (alternative to chat agent)
├── docs/
│   ├── HOW_IT_WORKS.md                # Deep technical walkthrough
│   ├── ORBIT_QUERIES.md               # All Orbit queries used with explanations
│   ├── DEVPOST_SUBMISSION.md          # Hackathon submission writeup
│   └── VIDEO_SCRIPT.md                # Demo video script
├── demo/sentinel/index.html           # Standalone browser panel (sample data)
├── scripts/                           # Query and skill validators
├── gitlab-ci.yml                      # Validation pipeline
└── examples/
    └── sample_output.md               # Full example impact brief
```

---

## Why This Matters

Modern software is a graph, not a tree. Files import each other across service boundaries. Vulnerabilities propagate through dependency chains. The humans who really understand a piece of code may not be the ones assigned to review it.

GitLab Orbit is the first time all of that graph has been queryable in one place. Sentinel is the first agent that puts that graph to work at the exact moment it matters most: when someone is about to merge code that could ripple across your entire organization.

The use case generalizes. Any team doing code review benefits. The bigger the group, the higher the value.

---

## Contributing

Issues and MRs are welcome. Start with [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) for the technical walkthrough and [docs/ORBIT_QUERIES.md](docs/ORBIT_QUERIES.md) for the query set.

---

## CAD model and simulation

Designed dependency graph system with five core node types plus a reviewer lookup, modelled as a graph appliance. The portfolio CAD model is in [`cad/`](cad/): a parametric CadQuery assembly with 45 named parts and 55,411 triangles ([`sentinel.glb`](cad/sentinel.glb), [`sentinel.step.gz`](cad/sentinel.step.gz)), designed, modelled and validated against its intended extents of 300 x 301.9 x 124.2 mm.

## License

MIT. See [LICENSE](LICENSE).

---

*Built for the GitLab Transcend Hackathon 2026. Powered by GitLab Orbit.*
