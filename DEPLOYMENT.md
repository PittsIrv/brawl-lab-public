# Cloud refresh setup

The public site is https://brawl-lab-ten.vercel.app. Its API key is never shipped to browsers.

The daily job runs at 10:00 UTC (6 AM New York in daylight saving time, 5 AM in standard time). PRs and pushes only verify the source. Deployment is restricted to manual or scheduled runs on the protected main branch.

In GitHub Settings → Environments → production, configure:

- `BRAWL_STARS_API_TOKEN`: official developer API key, accessed through the existing RoyaleAPI proxy.
- `BRAWL_SEASON_PROBE_TAG`: a valid player tag for checking the current official Ranked season; no personal history is collected by this job.
- `VERCEL_TOKEN`: deployment access for the existing Brawl Lab Vercel project.

Configure credentials directly in GitHub, never in source or chat. Set repository variable `PUBLIC_REFRESH_ENABLED=true` only after those secrets and production branch restrictions are configured. Dispatch the workflow and confirm its deployed-version readback before relying on the daily schedule.

Official news/release-note text changes stop the job for review. Source data older than 72 hours, new Ranked season, roster changes, failed optimizer convergence or failed validation also stop release. Reviewed regime evidence lives in `ml/public-refresh-baseline.json`. Never alter its timestamp merely to silence an expiry warning. The historical win-window experiment retains its own original dates.

The workflow uploads only audited compiled output, never raw training records or server secrets. Enable GitHub Actions failure notifications so stopped refreshes are visible. A saved schedule alone does not prove unattended deployment works.

## November 10 current-patch recovery

The reviewed November 3 update replaces the September baseline. Eligible matches
start November 4 00:00 UTC, conservatively excluding the entire release day because
the maintenance completion timestamp is not independently established. The job
verifies the official Ranked season separately; provider season55 is not that ID.
Training starts from scratch with no earlier weights, uses only the reviewed patch
and season, and caps the window at 21 days. Time-separated validation/test days
and release gates remain required. No older patch is used to fill sparse tiers.

The public provider revision f49a208cbc6a00dcfebfc0fba92ccc6b540ee73f contains
6,399,077 rows, ends November 6 02:35:30 UTC, and has 742,488 raw rows dated
November 4 onward. These are not yet filtered/deduplicated training counts. It is
stale on November 10 and supplies only two complete eligible days. No current
model can honestly be released from that snapshot under the existing gates.

Expected upstream blockers now publish a status-only release with the reason and
last attempt date, while disabling all archived model recommendations. They retry
daily. Unexpected processing/build/deployment errors still fail CI. The UI also
marks the status overdue after 36 hours, so a status release cannot hide an outage.

The official news check compares gameplay-update links inside main, not promotional
copy or navigation. Reviewed release notes are hashed inside main; gameplay edits
still require review. This is not fully automatic patch interpretation.

The November notes describe picks/bans in the game Battle Log, not a developer API
contract. The current parquet and provider documentation contain no bans/order.
Each cloud run probes the official battle log, emitting only a count of Ranked
records and recognized draft-field names, never tags, values, or raw responses.
A missing field in a small sample does not prove universal API absence.

### Revised current-patch evidence policy

Upstream scheduled Ingest run 42730192972 on November 10 skipped ingestion because
season55 was past its seven-day opening window. Waiting for the daily collector
is therefore not a freshness strategy. The public consumer cannot change that
external schedule.

For the current-patch candidate, use an explicit seven-day maximum source age,
replacing the original arbitrary 72-hour check. This permits a NEW model fitted
only on November 4-6 matches; it does not renew the pre-patch model. Model expiry
is the earlier of build+3 days and newest-source-match+7 days. With two complete
patch days, use fixed chronological boundaries: train through November 4 22:00,
validate November 5 00:00-10:00, test November 5 12:00-24:00 UTC. Two-hour gaps,
minimum sample counts, calibration and held-out quality gates remain unchanged.
With four complete patch days, use the existing full-day holdouts. The rule is
chosen before looking at outcomes. If the candidate fails, publish the blocker.
The earlier 72-hour/two-day blocker description above documents the initial
investigation, not this revised policy. Continuing beyond November 13 02:35:30
UTC requires newer source matches; no build can extend that deadline.

## December 3 recovery and daily official sampling

Reviewed official season 51, provider partition season56 and November 11 balance
maintenance. The provider calendar and metadata place the reset on November 19
09:00 UTC; exclude that whole date and begin November 20. The official API must
still confirm season 51 each run. Conservative next boundary is December 17
09:00 UTC; changed official season/patch continues to stop training for review.

Supercell moved its blog URLs. The reviewed article and gameplay-link list now
use the canonical /brawlstars/en/blog paths. Current archived data ends November
26 04:55:13 UTC, revision fe1b75b2f08bc44ce1fb0a6b859738502af52060.

To avoid repeating the season-opening-data stall, each run samples up to 9,000
known Ranked players at up to ten API requests/second, with bounded retries and
authentication/rate/failure handling. Seeds are selected independently of outcomes
from recent archive row groups and balanced by their recorded rank bands. Recent
logs are reconstructed into complete first-to-two sets only; team membership,
brawlers, map, mode, chronology and result validity must agree. Truncated oldest
groups are discarded. This conservative reconstruction does not recover draft
order and may miss sets. Raw tags/logs/merged parquet remain runner-temporary and
are never published as artifacts or committed. It is not a persistent personal
history collector and cannot recover matches outside the API's rolling logs.

Archive and new observations are deduplicated by the existing preparation path,
restricted to the reviewed current patch/season and recent 21-day window. Use all
eligible input rows before existing per-split caps, instead of discarding 75% of
the new sample. Outcome-safe chronological split gaps, minimum counts, optimizer,
calibration, held-out quality gates, and seven-day source-age deadline remain.
Future season boundaries still require review; this change implements ongoing
sampling within a reviewed season, not automatic interpretation of patches.

Live-sample follow-up: the first 3,000-player run collected 13,713 complete-set
observations with zero request failures, but the complete-day split discarded the
current day and left only 197/303 Mythic/Legendary validation sets. Increase the
bounded sample to 9,000 players at at most ten requests/second (429 backoff remains).
For live samples use the latest complete UTC hour, fixed twelve-hour validation
and test windows and two-hour embargoes. This is chosen for rolling-log coverage,
not prediction scores; all per-rank count and held-out performance gates remain.
Archive-only refreshes retain their complete-day protocol. Patch fingerprints
must be computed from UTF-8 bytes, matching production decoding.

### Verified December 3 release

Cloud run 47220446937 (reviewed source d9206cb) collected 9,000 logs with zero
request failures and 40,489 complete-set observations before deduplication. Newest
source match: December 3 23:00:22 UTC. Released snapshot 20261203T230343Z uses
official Ranked season 51 and the reviewed November 11 patch.

Mythic: 287,981 / 1,650 / 3,891 train/validation/test sets; test log loss
0.65768, Brier 0.23263, AUC 0.65269. Legendary: 110,193 / 2,784 / 8,999;
log loss 0.66319, Brier 0.23547, AUC 0.63713. Both passed existing gates.
Masters (1,826 / 954 / 4,592) and Pro (zero) remain insufficient-data.
Matching positive-pair and opposing-pair aggregates were rebuilt.

Vercel deployed asset /assets/index-U6HNSPtR.js. The immediate cloud read-back
failed because the production alias briefly served the previous HTML. A subsequent
exact-asset/version/status verification passed, including private-route 404s, and
browser checks confirmed current-season final-pick probabilities, hot picks,
combo discovery and counter discovery. The cloud run remains marked failed for
that initial check; do not misreport it as a successful full workflow.

The verifier now retries alias propagation up to twelve times, five seconds apart,
with per-request timeouts. It still requires the exact expected asset, version and
status, and checks private routes. Tests cover delayed propagation, an indefinitely
stale asset, and a failed HTTP response. No retraining is needed for this verifier
change; the live release above was checked independently.
