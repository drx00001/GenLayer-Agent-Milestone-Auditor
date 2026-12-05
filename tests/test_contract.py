"""Contract rules loaded with a GenLayer stand-in. No model call and no network."""

import sys
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))

from load_contract import CONTRACT_PATH, load_auditor


def verdict(status="revision", score=70, release=5000, reason="Tests are still missing."):
    return {
        "status": status,
        "score": score,
        "release_bps": release,
        "reason": reason,
    }


class ContractRulesTest(unittest.TestCase):
    def setUp(self):
        self.module = load_auditor()
        def unset_prompt(*args, **kwargs):
            raise AssertionError("test did not stub gl.nondet.exec_prompt")

        self.module.gl.nondet.exec_prompt = unset_prompt
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict()

    def make(self, release=8500, revision=5000, reject=0):
        return self.module.AgentMilestoneAuditor(
            "AI Agent Delivery Milestone Audit",
            "Ship the contract, tests, and frontend.",
            release,
            revision,
            reject,
        )

    def submit(self, auditor, score=80, evidence_hash=None, evidence="{}"):
        return auditor.submit_milestone(
            "Sample milestone",
            evidence,
            evidence_hash or ("a" * 64),
            score,
        )

    def assert_user_error(self, message, fn):
        with self.assertRaises(self.module.gl.vm.UserError) as caught:
            fn()
        self.assertEqual(str(caught.exception), message)

    def test_runner_pin_is_the_first_line(self):
        first = CONTRACT_PATH.read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(
            first,
            '# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }',
        )

    def test_initial_views(self):
        auditor = self.make()
        self.assertEqual(
            auditor.latest_verdict(),
            "id=0;status=not_submitted;score=0;release_bps=0;evidence_hash=;reason=No milestone evidence submitted",
        )
        self.assertEqual(auditor.progress(), "submissions=0;accepted=0;disputed=0")

    def test_threshold_boundaries(self):
        self.make(10000, 10000, 10000)
        self.make(10000, 0, 0)
        self.make(0, 0, 0)
        self.assert_user_error(
            "bps thresholds must be release >= revision >= reject",
            lambda: self.make(4999, 5000, 0),
        )
        self.assert_user_error(
            "bps thresholds must be between 0 and 10000",
            lambda: self.make(10001, 0, 0),
        )
        self.assert_user_error(
            "bps thresholds must be between 0 and 10000",
            lambda: self.make(100, -1, -2),
        )

    def test_submission_input_bounds(self):
        auditor = self.make()
        self.submit(auditor, score=0)
        self.submit(auditor, score=100)
        self.assert_user_error(
            "deterministic_score must be 0..100",
            lambda: self.submit(auditor, score=-1),
        )
        self.assert_user_error(
            "deterministic_score must be 0..100",
            lambda: self.submit(auditor, score=101),
        )
        self.submit(auditor, evidence_hash="b" * 16)
        self.assert_user_error(
            "evidence_hash is too short",
            lambda: self.submit(auditor, evidence_hash="c" * 15),
        )

    def test_failed_verdict_does_not_change_stored_state(self):
        auditor = self.make()
        before = auditor.latest_verdict()
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="accepted", score=99, release=8499, reason="Short of the release floor."
        )
        self.assert_user_error(
            "accepted verdict must meet release threshold",
            lambda: self.submit(auditor),
        )
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="rejected", score=10, release=5001, reason="Release is too high for rejection."
        )
        self.assert_user_error(
            "rejected verdict cannot set release_bps above the revision threshold",
            lambda: self.submit(auditor),
        )
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="maybe", score=10, release=0, reason="Not a known status."
        )
        self.assert_user_error("invalid status", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: "accepted"
        self.assert_user_error("verdict must be a JSON object", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: {
            "status": "rejected",
            "score": 1,
            "release_bps": 0,
        }
        self.assert_user_error("verdict missing reason", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(reason="  ")
        self.assert_user_error("verdict reason must be a non-empty string", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(score="nope")
        self.assert_user_error("invalid score or release_bps", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="rejected", score=101, release=0, reason="Score is above 100."
        )
        self.assert_user_error("invalid score or release_bps", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="rejected", score=-1, release=0, reason="Score is below 0."
        )
        self.assert_user_error("invalid score or release_bps", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="rejected", score=10, release=10001, reason="Release is above 10000."
        )
        self.assert_user_error("invalid score or release_bps", lambda: self.submit(auditor))
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="rejected", score=10, release=-1, reason="Release is negative."
        )
        self.assert_user_error("invalid score or release_bps", lambda: self.submit(auditor))
        self.assertEqual(auditor.latest_verdict(), before)
        self.assertEqual(auditor.progress(), "submissions=0;accepted=0;disputed=0")

    def test_accepted_and_rejected_thresholds_are_inclusive(self):
        auditor = self.make()
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="accepted", score=90, release=8500, reason="Meets the release floor."
        )
        stored = self.submit(auditor, evidence_hash="d" * 64)
        self.assertIn("status=accepted", stored)
        self.assertIn("release_bps=8500", stored)
        self.assertIn("evidence_hash=" + "d" * 64, stored)
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="rejected", score=10, release=5000, reason="At the revision ceiling."
        )
        self.submit(auditor)
        self.assertEqual(auditor.latest_status, "rejected")
        self.assertEqual(auditor.latest_release_bps, 5000)

    def test_counts_follow_stored_statuses(self):
        auditor = self.make()
        scripted = iter(
            [
                verdict(status="accepted", score=95, release=9000, reason="Complete and runnable."),
                verdict(status="disputed", score=50, release=2500, reason="Logs contradict the notes."),
                verdict(status="revision", score=70, release=5000, reason="Frontend is still missing."),
                verdict(status="rejected", score=10, release=0, reason="Only a stub was submitted."),
            ]
        )
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: next(scripted)
        for _ in range(4):
            self.submit(auditor)
        self.assertEqual(auditor.progress(), "submissions=4;accepted=1;disputed=1")
        self.assertEqual(auditor.latest_submission_id, 4)
        self.assertEqual(auditor.latest_status, "rejected")
        self.assertEqual(auditor.latest_reason, "Only a stub was submitted.")

    def test_validator_score_is_stored_instead_of_the_pre_score(self):
        auditor = self.make()
        prompts = []

        def exec_prompt(prompt, response_format="json"):
            prompts.append((prompt, response_format))
            return verdict(status="rejected", score=20, release=0, reason="Evidence text is empty.")

        def run_nondet(leader_fn, validator_fn):
            recorded["leader"] = leader_fn
            recorded["validator"] = validator_fn
            return verdict(status="rejected", score=20, release=0, reason="Evidence text is empty.")

        recorded = {}
        self.module.gl.nondet.exec_prompt = exec_prompt
        self.module.gl.vm.run_nondet_unsafe = run_nondet
        self.submit(auditor, score=100, evidence="{}")
        recorded["leader"]()
        self.assertEqual(prompts[0][1], "json")
        self.assertIn("Deterministic pre-score:\n100/100", prompts[0][0])
        self.assertIn("Evidence JSON:\n{}", prompts[0][0])
        self.assertIn("Evidence hash:\n" + "a" * 64, prompts[0][0])
        self.assertIn("Milestone:\nSample milestone", prompts[0][0])
        self.assertIn("Ship the contract, tests, and frontend.", prompts[0][0])
        self.assertEqual(auditor.latest_score, 20)
        self.assertEqual(auditor.latest_status, "rejected")

        leader_payload = verdict(status="rejected", score=22, release=400, reason="leader")
        self.assertTrue(recorded["validator"](self.module.gl.vm.Return(leader_payload)))
        self.assertFalse(
            recorded["validator"](
                self.module.gl.vm.Return(verdict(status="rejected", score=40, release=0, reason="leader"))
            )
        )
        self.assertFalse(recorded["validator"](leader_payload))

    def test_revision_and_disputed_can_use_the_full_release_range(self):
        auditor = self.make()
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="revision", score=70, release=10000, reason="Revision at the top of the range."
        )
        self.submit(auditor)
        self.assertEqual(auditor.latest_status, "revision")
        self.assertEqual(auditor.latest_release_bps, 10000)
        self.assertEqual(auditor.progress(), "submissions=1;accepted=0;disputed=0")
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="disputed", score=40, release=0, reason="Disputed at zero release."
        )
        self.submit(auditor)
        self.assertEqual(auditor.progress(), "submissions=2;accepted=0;disputed=1")

    def test_non_integer_verdict_numbers_are_truncated(self):
        auditor = self.make()
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: {
            "status": "revision",
            "score": 70.9,
            "release_bps": 5000.2,
            "reason": "Truncated with int() before the range check.",
        }
        self.submit(auditor)
        self.assertEqual(auditor.latest_score, 70)
        self.assertEqual(auditor.latest_release_bps, 5000)
        self.module.gl.vm.run_nondet_unsafe = lambda leader_fn, validator_fn: verdict(
            status="revision", score="66", release="1000", reason="Numeric strings are accepted by int()."
        )
        self.submit(auditor)
        self.assertEqual(auditor.latest_score, 66)
        self.assertEqual(auditor.latest_release_bps, 1000)

    def test_agreement_window(self):
        agree = self.module.verdicts_agree
        base = verdict(status="revision", score=70, release=5000)
        self.assertTrue(agree(base, verdict(status="revision", score=78, release=5500)))
        self.assertTrue(agree(base, verdict(status="revision", score=62, release=4500)))
        self.assertFalse(agree(base, verdict(status="revision", score=79, release=5000)))
        self.assertFalse(agree(base, verdict(status="revision", score=70, release=5501)))
        self.assertFalse(agree(base, verdict(status="accepted", score=70, release=5000)))
        self.assertFalse(agree(base, {"status": "revision"}))
        self.assertFalse(agree("revision", base))


if __name__ == "__main__":
    unittest.main(verbosity=2)
