# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

"""Audit one AI-agent milestone and store the validator verdict.

The buyer sets release, revision, and reject thresholds in basis points.
``submit_milestone`` checks the caller-supplied pre-score and evidence hash,
asks GenLayer validators for a status, score, release recommendation, and
reason, then checks that verdict before storing it.

The contract does not recompute the SHA-256 hash or the pre-score, and it
does not hold or transfer tokens. ``release_bps`` on a verdict is a
recommendation stored with the result.
"""

from genlayer import *

MAX_BPS = 10000
MAX_SCORE = 100
MIN_EVIDENCE_HASH_LENGTH = 16
SCORE_AGREEMENT = 8
RELEASE_BPS_AGREEMENT = 500
VERDICT_STATUSES = ("accepted", "revision", "rejected", "disputed")


def _fail(message: str) -> None:
    raise gl.vm.UserError(message)


def validate_thresholds(release_bps: int, revision_bps: int, reject_bps: int) -> None:
    if release_bps < revision_bps or revision_bps < reject_bps:
        _fail("bps thresholds must be release >= revision >= reject")
    if reject_bps < 0 or release_bps > MAX_BPS:
        _fail("bps thresholds must be between 0 and 10000")


def validate_submission(deterministic_score: int, evidence_hash: str) -> None:
    if deterministic_score < 0 or deterministic_score > MAX_SCORE:
        _fail("deterministic_score must be 0..100")
    # The caller supplies the hash. Length is checked here; SHA-256 is not recomputed.
    if len(evidence_hash) < MIN_EVIDENCE_HASH_LENGTH:
        _fail("evidence_hash is too short")


def coerce_verdict(result):
    if not isinstance(result, dict):
        _fail("verdict must be a JSON object")
    for key in ("status", "score", "release_bps", "reason"):
        if key not in result:
            _fail("verdict missing " + key)
    reason = result["reason"]
    if not isinstance(reason, str) or reason.strip() == "":
        _fail("verdict reason must be a non-empty string")
    try:
        score = int(result["score"])
        release = int(result["release_bps"])
    except (TypeError, ValueError):
        _fail("invalid score or release_bps")
    return result["status"], score, release, reason


def validate_verdict(status, score: int, release: int, release_floor: int, revision_ceiling: int) -> None:
    if status not in VERDICT_STATUSES:
        _fail("invalid status")
    if score < 0 or score > MAX_SCORE or release < 0 or release > MAX_BPS:
        _fail("invalid score or release_bps")
    if status == "accepted" and release < release_floor:
        _fail("accepted verdict must meet release threshold")
    if status == "rejected" and release > revision_ceiling:
        _fail("rejected verdict cannot set release_bps above the revision threshold")


def verdicts_agree(leader, mine) -> bool:
    """Compare two verdict payloads using the contract's agreement window.

    ``leader`` and ``mine`` are the JSON objects, not ``gl.vm.Return`` wrappers.
    A malformed payload disagrees.
    """
    if not isinstance(leader, dict) or not isinstance(mine, dict):
        return False
    try:
        score_delta = abs(int(mine["score"]) - int(leader["score"]))
        release_delta = abs(int(mine["release_bps"]) - int(leader["release_bps"]))
    except (KeyError, TypeError, ValueError):
        return False
    return (
        mine.get("status") == leader.get("status")
        and score_delta <= SCORE_AGREEMENT
        and release_delta <= RELEASE_BPS_AGREEMENT
    )


def build_prompt(
    project_name: str,
    buyer_requirements: str,
    milestone_name: str,
    deterministic_score: int,
    evidence_hash: str,
    evidence_json: str,
) -> str:
    return "\n".join(
        [
            "You are a GenLayer validator auditing an AI agent milestone.",
            "",
            "Project:",
            project_name,
            "",
            "Buyer requirements:",
            buyer_requirements,
            "",
            "Milestone:",
            milestone_name,
            "",
            "Deterministic pre-score:",
            f"{deterministic_score}/100",
            "",
            "Evidence hash:",
            evidence_hash,
            "",
            "Evidence JSON:",
            evidence_json,
            "",
            "Decide whether the submitted evidence proves the milestone is complete.",
            "Evaluate completeness, test evidence, user-facing integration, reproducibility,",
            "and whether the evidence directly satisfies the buyer requirements.",
            "",
            "Return strict JSON:",
            "{",
            '  "status": "accepted" or "revision" or "rejected" or "disputed",',
            '  "score": integer from 0 to 100,',
            '  "release_bps": integer from 0 to 10000,',
            '  "reason": "one concrete technical sentence"',
            "}",
            "",
            "Use accepted only for complete work with runnable evidence.",
            "Use disputed when evidence conflicts or needs human review.",
        ]
    )


class AgentMilestoneAuditor(gl.Contract):
    """Stores buyer thresholds and the latest milestone verdict."""

    project_name: str
    buyer_requirements: str
    release_bps: int
    revision_bps: int
    reject_bps: int
    submission_count: int
    accepted_count: int
    disputed_count: int
    latest_submission_id: int
    latest_status: str
    latest_score: int
    latest_release_bps: int
    latest_evidence_hash: str
    latest_reason: str

    def __init__(
        self,
        project_name: str,
        buyer_requirements: str,
        release_bps: int,
        revision_bps: int,
        reject_bps: int,
    ):
        validate_thresholds(release_bps, revision_bps, reject_bps)
        self.project_name = project_name
        self.buyer_requirements = buyer_requirements
        self.release_bps = release_bps
        self.revision_bps = revision_bps
        self.reject_bps = reject_bps
        self.submission_count = 0
        self.accepted_count = 0
        self.disputed_count = 0
        self.latest_submission_id = 0
        self.latest_status = "not_submitted"
        self.latest_score = 0
        self.latest_release_bps = 0
        self.latest_evidence_hash = ""
        self.latest_reason = "No milestone evidence submitted"

    @gl.public.view
    def latest_verdict(self) -> str:
        return (
            f"id={self.latest_submission_id};"
            f"status={self.latest_status};"
            f"score={self.latest_score};"
            f"release_bps={self.latest_release_bps};"
            f"evidence_hash={self.latest_evidence_hash};"
            f"reason={self.latest_reason}"
        )

    @gl.public.view
    def progress(self) -> str:
        return (
            f"submissions={self.submission_count};"
            f"accepted={self.accepted_count};"
            f"disputed={self.disputed_count}"
        )

    @gl.public.write
    def submit_milestone(
        self,
        milestone_name: str,
        evidence_json: str,
        evidence_hash: str,
        deterministic_score: int,
    ) -> str:
        validate_submission(deterministic_score, evidence_hash)
        prompt = build_prompt(
            self.project_name,
            self.buyer_requirements,
            milestone_name,
            deterministic_score,
            evidence_hash,
            evidence_json,
        )

        def leader_fn():
            return gl.nondet.exec_prompt(prompt, response_format="json")

        def validator_fn(leaders_res) -> bool:
            if not isinstance(leaders_res, gl.vm.Return):
                return False
            mine = leader_fn()
            return verdicts_agree(leaders_res.calldata, mine)

        result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)
        status, score, release, reason = coerce_verdict(result)
        validate_verdict(status, score, release, self.release_bps, self.revision_bps)

        self.submission_count += 1
        self.latest_submission_id = self.submission_count
        self.latest_status = status
        self.latest_score = score
        self.latest_release_bps = release
        self.latest_evidence_hash = evidence_hash
        self.latest_reason = reason
        if status == "accepted":
            self.accepted_count += 1
        if status == "disputed":
            self.disputed_count += 1
        return self.latest_verdict()
