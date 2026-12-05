# GenLayer Agent Milestone Auditor

[![Tests](https://github.com/drx00001/GenLayer-Agent-Milestone-Auditor/actions/workflows/tests.yml/badge.svg)](https://github.com/drx00001/GenLayer-Agent-Milestone-Auditor/actions/workflows/tests.yml)

A GenLayer Intelligent Contract that records a validator verdict for one AI-agent milestone.

A buyer sets the project requirements and three basis-point thresholds. An agent submits a milestone name, an evidence JSON string, a SHA-256 hash of that JSON, and a pre-score from 0 to 100. Validators agree on `accepted`, `revision`, `rejected`, or `disputed`, plus a score, a recommended `release_bps`, and a reason. The contract checks that verdict and stores it.

## Try it from the repository root

The tests use the Python standard library. [GitHub Actions](.github/workflows/tests.yml) runs them on Python 3.11 and 3.12. They load the contract with a stand-in for the GenLayer runtime. They do not call a model, and the workflow does not run the contract inside GenVM.

```bash
python3 -m unittest discover -s tests -v
```

`python3 tests/test_policy.py` runs only the pre-score file. The command above is the full suite.

The evidence page is a static file. Serve it so the browser can use the Web Crypto API:

```bash
python3 -m http.server 8000
```

Open http://127.0.0.1:8000/app/. The controls are labeled in Chinese and English. The same checklist and notes always produce the same SHA-256 hash. **Copy constructor** and **Copy submit_milestone** copy the JSON arrays a Studio call expects. The page does not send a transaction.

## Limits

- The contract does not hold or transfer tokens. A verdict's `release_bps` is a recommendation stored with the result.
- The contract does not recompute the hash or the pre-score. It rejects a pre-score outside 0–100 and a hash shorter than 16 characters, then puts both in the validator prompt.
- `reject_bps` is stored and must sit at or below `revision_bps`. `submit_milestone` does not compare a verdict to it.
- No Studio deployment, transaction, or contract address is recorded in this repository.
- A float or numeric string in a verdict is truncated with `int()` before the range check. `70.9` is stored as `70`.

## 中文摘要

这是一个 GenLayer 智能合约，用来记录 AI 代理一次里程碑交付的验证者结论。买家设定项目要求和三个基点阈值。代理提交里程碑名称、证据 JSON、该 JSON 的 SHA-256，以及 0 到 100 的预评分。验证者给出 `accepted`、`revision`、`rejected` 或 `disputed`，以及分数、建议的 `release_bps` 和一句理由。

合约不托管、不转账，也不重算哈希或预评分。本仓库没有已部署的合约地址。GitHub Actions 只跑单元测试，不在 GenVM 里执行合约。

在仓库根目录：

```bash
python3 -m unittest discover -s tests -v
python3 -m http.server 8000
```

打开 http://127.0.0.1:8000/app/ 。同一组勾选和备注会得到同一个哈希。按钮 **Copy constructor** 和 **Copy submit_milestone** 复制 Studio 要的 JSON。

## Checks

Constructor rule: `release_bps >= revision_bps >= reject_bps`, with `reject_bps >= 0` and `release_bps <= 10000`.

`submit_milestone(milestone_name, evidence_json, evidence_hash, deterministic_score)` then requires a verdict where:

- `status` is `accepted`, `revision`, `rejected`, or `disputed`
- `score` is 0–100 and `release_bps` is 0–10000
- `reason` is a non-empty string
- `accepted` has `release_bps` at least the configured release threshold
- `rejected` has `release_bps` at most the configured revision threshold

`revision` and `disputed` are not capped by those two thresholds beyond the 0–10000 range. Validators agree when the status matches, scores differ by at most 8, and `release_bps` values differ by at most 500. A failed check leaves stored state unchanged.

`latest_verdict()` returns the latest id, status, score, `release_bps`, evidence hash, and reason. `progress()` returns submission, accepted, and disputed counts.

The page's pre-score weights are `contract` 25, `tests` 20, `frontend` 20, `deployment_steps` 20, and `screenshots_or_logs` 15. Its local band is 85–100 `accepted`, 65–84 `revision`, 40–64 `disputed`, and below 40 `rejected`. That band is `scoring.local_band`. The contract does not use it, and it does not store the illustrative release numbers in `scoring.py`.

The field table, prompt, and agreement details are in [docs/architecture.md](docs/architecture.md).

## Layout

```text
contracts/agent_milestone_auditor.py   Studio contract, one file, pinned runner
scoring.py                             pre-score weights and the local band
app/index.html                         static call-argument builder
tests/                                 pre-score tests and contract-rule tests
docs/architecture.md                   state, checks, and what validators decide
docs/studio.md                         manual Studio steps, no deployment claimed
.github/workflows/tests.yml            Python 3.11 and 3.12 unit tests
LICENSE                                MIT
```

## GenLayer Studio

Load `contracts/agent_milestone_auditor.py` at https://studio.genlayer.com/contracts. Keep the first line. It pins the `py-genlayer` runner hash GenLayer networks require. A sample constructor, in `__init__` order, is release `8500`, revision `5000`, reject `0`. The click path and the JSON are in [docs/studio.md](docs/studio.md). Run the contract in Studio, not as a plain local Python script.

## License

[MIT](LICENSE). Copyright (c) 2026 drx00001.
