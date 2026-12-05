# GenLayer Agent Milestone Auditor

A GenLayer Intelligent Contract that audits one AI-agent milestone and stores the validator verdict.

A buyer sets the project requirements and three basis-point thresholds. The agent submits a milestone name, an evidence JSON string, an evidence hash, and a deterministic pre-score from 0 to 100. GenLayer validators must agree on a status (`accepted`, `revision`, `rejected`, or `disputed`), a score, a recommended `release_bps`, and a reason. The contract checks that verdict, then stores it.

This repository contains the contract, a static page that builds the call arguments, local tests for the pre-score and the contract checks, and docs for a manual Studio run.

The contract does not hold or transfer tokens. `release_bps` on a verdict is a recommendation stored with the result. The contract does not recompute the SHA-256 hash or the pre-score; validators see both in the prompt. No Studio deployment, transaction, or contract address is recorded here.

## 中文摘要

这是一个 GenLayer 智能合约，用来审计 AI 代理的一次里程碑交付，并保存验证者结论。

买家设定项目要求和三个基点阈值（`release_bps`、`revision_bps`、`reject_bps`）。代理提交里程碑名称、证据 JSON、证据哈希，以及 0 到 100 的确定性预评分。验证者给出 `accepted`、`revision`、`rejected` 或 `disputed`，以及分数、建议的 `release_bps` 和一句理由。合约检查这些字段后再写入状态。

合约不托管、不转账，也不在链上重算哈希或预评分。本仓库没有已部署的合约地址。

在仓库根目录运行：

```bash
python3 -m unittest discover -s tests -v
```

前端是静态页面。同样在仓库根目录执行 `python3 -m http.server 8000`，打开 http://127.0.0.1:8000/app/ 。页面按钮是「生成调用参数 / Build arguments」。规则、边界和 Studio 步骤见下面的英文说明。

## Repository layout

```text
contracts/agent_milestone_auditor.py   Studio contract (single file, pinned runner)
scoring.py                             pre-score weights and the local band
app/index.html                         static page that builds call arguments
tests/test_policy.py                   weights, local bands, page/source match
tests/test_contract.py                 constructor, verdict checks, stored state
tests/load_contract.py                 GenLayer stand-in used by the contract tests
docs/architecture.md                   state, checks, and what is left to validators
docs/studio.md                         manual Studio steps, with no deployment claimed
.github/workflows/tests.yml            GitHub Actions, Python 3.11 and 3.12
LICENSE                                MIT
```

## Submission flow

1. Deploy `AgentMilestoneAuditor` with a project name, buyer requirements, and thresholds. Thresholds must satisfy `release_bps >= revision_bps >= reject_bps`, with `reject_bps >= 0` and `release_bps <= 10000`.
2. Build an evidence JSON object. The page weights `contract` 25, `tests` 20, `frontend` 20, `deployment_steps` 20, and `screenshots_or_logs` 15.
3. Hash that JSON with SHA-256 and call `submit_milestone` with the milestone name, the JSON string, the hash, and the pre-score.
4. Validators return the final status, score, `release_bps`, and reason. The contract stores those validator numbers, not the pre-score.

`reject_bps` is stored and participates in the constructor ordering check. `submit_milestone` does not compare a verdict against it.

An `accepted` verdict must have `release_bps` at least the configured release threshold. A `rejected` verdict cannot have `release_bps` above the configured revision threshold. `revision` and `disputed` only have to fall inside 0–10000. Scores stay inside 0–100. The reason has to be a non-empty string.

Validators agree when the status matches, the scores differ by at most 8, and the `release_bps` values differ by at most 500.

`latest_verdict()` returns the latest id, status, score, `release_bps`, evidence hash, and reason. `progress()` returns submission, accepted, and disputed counts. A check that fails does not change stored state.

The page also shows a local band for the pre-score: 85–100 `accepted`, 65–84 `revision`, 40–64 `disputed`, and below 40 `rejected`. That band is `scoring.local_band`. The contract does not use it. The illustrative release numbers attached to the band in `scoring.py` (10000, 5000, 2500, 0) are not written on-chain.

Details and the non-goals are in [docs/architecture.md](docs/architecture.md).

## Local tests

From the repository root, with Python 3.11 or 3.12 and the standard library only:

```bash
python3 -m unittest discover -s tests -v
```

CI runs that command on Python 3.11 and 3.12 (`.github/workflows/tests.yml`).

The contract tests do not import the real GenLayer package, do not call a model, and do not deploy anything. They load `contracts/agent_milestone_auditor.py` with a small stand-in that provides `gl.Contract`, `UserError`, and a replaceable `run_nondet_unsafe`. The policy tests cover the original three evidence packages (complete = 100, missing tests = 80, contract only = 25) plus the band boundaries. They also check that `app/index.html` still contains the same weights.

`python3 tests/test_policy.py` still runs the policy file on its own. The command above is the full suite.

## Frontend

`app/index.html` is a static page. The controls are labeled in Chinese and English. Serve it from the repository root so the browser can use the Web Crypto API:

```bash
python3 -m http.server 8000
```

Open http://127.0.0.1:8000/app/.

The page fills constructor arguments, evidence JSON, the SHA-256 hash, and the pre-score on load, and it refreshes them when a field changes. **生成调用参数 / Build arguments** refreshes them again. If `release` / `revision` / `reject` break the constructor rule, the page says so and still shows the JSON. Copy the `submit_milestone` arguments into Studio after a real deploy. The hash covers `notes` and `generated_at`, so it changes when those change.

## GenLayer Studio

Studio steps, the sample constructor JSON, and the official docs links are in [docs/studio.md](docs/studio.md). Short version: load `contracts/agent_milestone_auditor.py` at https://studio.genlayer.com/contracts, deploy with release `8500`, revision `5000`, and reject `0`, then call `submit_milestone` with the arguments from the page.

Keep the first line of the contract. It pins the `py-genlayer` runner hash GenLayer networks require. Run the contract in Studio, not as a plain local Python script.

## License

[MIT](LICENSE). Copyright (c) 2026 drx00001.
