# How the audit works

`AgentMilestoneAuditor` is one GenLayer Intelligent Contract. A buyer configures it. An agent submits evidence. Validators return a verdict. The contract checks that verdict and stores it.

## State

Constructor arguments are stored on the contract:

| Field | Role |
| --- | --- |
| `project_name` | Shown to validators |
| `buyer_requirements` | Shown to validators |
| `release_bps` | Minimum `release_bps` allowed on an `accepted` verdict |
| `revision_bps` | Maximum `release_bps` allowed on a `rejected` verdict |
| `reject_bps` | Stored buyer setting. It must be `<= revision_bps`. `submit_milestone` does not compare a verdict to it |

The constructor requires `release_bps >= revision_bps >= reject_bps`, `reject_bps >= 0`, and `release_bps <= 10000`.

Later fields track how many submissions were stored, how many of those were `accepted` or `disputed`, and the latest verdict. `latest_verdict()` prints the latest result. `progress()` prints the three counts. A failed check leaves those fields unchanged.

`revision` and `rejected` update the submission count only. They do not have their own counters.

## What the caller sends

`submit_milestone(milestone_name, evidence_json, evidence_hash, deterministic_score)` checks:

- `deterministic_score` is from 0 to 100
- `evidence_hash` is at least 16 characters

It does not parse `evidence_json`, does not recompute SHA-256, and does not recompute the pre-score from the evidence fields. The prompt includes the project, the buyer requirements, the milestone name, the pre-score, the hash, and the evidence text. Validators are what connect those pieces.

The evidence page hashes a JSON object with the five checklist fields and `notes`. It does not put a timestamp in that object, so the same checklist and notes always produce the same hash. The contract then stores the hash the caller submits after checking that it is at least 16 characters.

The pre-score weights live in `scoring.py` and `app/index.html`:

| Field | Weight |
| --- | --- |
| `contract` | 25 |
| `tests` | 20 |
| `frontend` | 20 |
| `deployment_steps` | 20 |
| `screenshots_or_logs` | 15 |

`scoring.local_band` maps that pre-score to a local label: 85–100 `accepted`, 65–84 `revision`, 40–64 `disputed`, below 40 `rejected`. The page shows this label as a local band. The contract does not call it, and it does not store those illustrative release numbers (10000, 5000, 2500, 0).

## What validators return

The leader asks the model for JSON with `status`, `score`, `release_bps`, and `reason`. Another validator runs the same prompt and agrees when:

- both statuses are equal
- the scores differ by at most 8
- the `release_bps` values differ by at most 500

A malformed payload disagrees. The contract then requires:

- `status` is `accepted`, `revision`, `rejected`, or `disputed`
- `score` is 0–100 and `release_bps` is 0–10000. A float or a numeric string is truncated with `int()` before this check, so `70.9` is stored as `70`.
- `reason` is a non-empty string
- `accepted` uses `release_bps >=` the configured release threshold
- `rejected` uses `release_bps <=` the configured revision threshold

The stored score and `release_bps` are the validator values, not the deterministic pre-score. `release_bps` is a recommendation recorded with the verdict. The contract does not hold or transfer tokens.

## What this repository does not do

- It does not deploy the contract. Studio steps are in [studio.md](studio.md). No contract address is recorded here.
- It does not call a model in the unit tests. Tests load the contract with a stand-in for the GenLayer runtime and pass in verdicts.
- It does not prove that a particular model will accept a particular evidence package. That depends on a live validator set.
