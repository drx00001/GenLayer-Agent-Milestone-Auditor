"""Deterministic pre-score shared by the local tests and app/index.html.

``score_evidence`` uses the same field weights as the static page.
``local_band`` maps that pre-score onto a label for local explanation.

Neither function is called by the Intelligent Contract. Validators choose
the stored status, score, and release_bps.
"""

WEIGHTS = {
    "contract": 25,
    "tests": 20,
    "frontend": 20,
    "deployment_steps": 20,
    "screenshots_or_logs": 15,
}

# Minimum pre-score, local label, illustrative release basis points.
# The release numbers are part of this local helper only.
BANDS = (
    (85, "accepted", 10000),
    (65, "revision", 5000),
    (40, "disputed", 2500),
)


def score_evidence(evidence: dict) -> int:
    return sum(weight for key, weight in WEIGHTS.items() if evidence.get(key))


def local_band(score: int):
    for minimum, status, release in BANDS:
        if score >= minimum:
            return status, release
    return "rejected", 0
