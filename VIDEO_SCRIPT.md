# Sentinel Demo Video Script
# Target: 2:30 — under the 3:00 hard cutoff
# Format: screen recording with voiceover

---

## [0:00 - 0:20] The hook — the problem in 20 seconds

SCREEN: Code diff in a GitLab MR. Simple-looking change to payments/processor.rb.

VOICEOVER:
"Here's a merge request. It changes PaymentProcessor.charge() — adding idempotency keys. 
The diff looks clean. The tests pass. A reviewer approves it. It merges.

Three hours later: the checkout API is down. It imported PaymentProcessor. Nobody knew."

SCREEN: Slow zoom on the MR diff.

VOICEOVER:
"The information that would have prevented this was already in GitLab. 
It just wasn't connected. Until now."

---

## [0:20 - 0:35] Introduce Sentinel

SCREEN: Cut to the MR sidebar, GitLab Duo panel open.

VOICEOVER:
"This is Sentinel. An Orbit-powered agent that runs a blast-radius analysis 
on any merge request — before anyone writes a review comment."

SCREEN: Type `/sentinel` in the Duo sidebar. Hit enter.

VOICEOVER:
"One command. That's all it takes."

---

## [0:35 - 1:20] Watch the traversal happen

SCREEN: Sentinel's progress messages appearing in the sidebar as it works.

VOICEOVER (as each line appears):
"Sentinel calls GitLab Orbit's query_graph tool, starting with the changed files..."

"Then it finds every downstream project that imports those files — 
using Orbit's ImportedSymbol nodes, which track cross-project references."

"Then it pulls pipeline health data for each downstream consumer..."

"Open security findings, scoped to critical and high severity only..."

"And contributor history, to suggest the right reviewers."

SCREEN: "Impact brief posted to MR ✓"

VOICEOVER:
"Nineteen Orbit queries. Sixty seconds. Permanent note on the MR."

---

## [1:20 - 2:10] Read the brief — this is the money shot

SCREEN: Scroll through the Sentinel note on the MR. Slow, readable pace.

VOICEOVER:
"Three downstream projects import the changed file. 
Checkout-api, billing-worker, fraud-detection.

Twelve definition references to the changed method, across the group.

Now look at checkout-api's pipeline: 23% failure rate. 
Last run failed six hours ago. That's a flag — before we even look at the code.

Two open security findings. One critical CVE in payments-core.
And here — a high-severity finding about idempotency validation in checkout-api.
The exact concept this MR introduces. That connection would never have been found manually.

And three suggested reviewers. Number two is Alex Mukherjee — 
he owns checkout-api. CODEOWNERS wouldn't have surfaced him.
Orbit's contributor graph did."

---

## [2:10 - 2:30] Close — why this matters

SCREEN: Pull back to show the full MR page with the Sentinel note as one of the comments.

VOICEOVER:
"Sentinel doesn't replace the code review. It gives reviewers the full picture 
so they can actually do their job.

The blast radius. The pipeline risk. The security surface. The right people.
All from GitLab Orbit. All in 60 seconds. All before the first review comment.

This is what context-aware development looks like."

SCREEN: Fade to Sentinel logo + repo URL.

"Sentinel — gitlab.com/dwijjoshi14/sentinel-orbit-agent"

---

## Recording Notes

- Use a real GitLab project with real (sanitized) data if possible. If not, a clean demo group with 2-3 projects importing each other is fine.
- The traversal progress messages can be from a real Duo session or a clean screencast with the messages typed in — as long as the final brief is real Orbit data.
- Keep the brief scroll slow enough to actually read. Judges will pause it.
- No background music (rules say no copyrighted music; silence is safer than royalty-free that might get flagged).
- Resolution: 1080p minimum. Export at highest quality before uploading to YouTube (unlisted or public, not private).
- Caption the voiceover if possible — accessibility matters and judges may watch muted.

## Fallback Plan

If Orbit is not yet fully queryable on a free/test group in time for recording:
- Build the demo against Orbit's REST API directly (no agent needed for the brief itself)
- Record the agent calling the API and show the raw Orbit responses in the terminal
- Construct the brief manually from real API responses and show it being posted via `glab api` 
- This demonstrates the Orbit integration is real, even if the full agent flow isn't live yet
