# GenLayer Studio

Manual steps for loading this contract. This repository does not include a deployment, a transaction hash, or a contract address. Leave those out until a run you actually did exists outside this repo.

Official references:

- Studio app: https://studio.genlayer.com/contracts
- Studio overview: https://docs.genlayer.com/developers/intelligent-contracts/tools/genlayer-studio
- Deploying a contract: https://docs.genlayer.com/developers/intelligent-contracts/tools/genlayer-studio/deploying-contract

## Load and deploy

1. Open https://studio.genlayer.com/contracts and fund the Studio account with the faucet if the environment asks for a fee.
2. Choose Add From File and load `contracts/agent_milestone_auditor.py`. The file is self-contained. Its first line pins the `py-genlayer` runner hash. Do not remove that line.
3. Open Run and Debug. Studio reads the constructor types from `__init__`.
4. Paste this JSON. The order is `project_name`, `buyer_requirements`, `release_bps`, `revision_bps`, `reject_bps`:

```json
[
  "AI Agent Delivery Milestone Audit",
  "Agent must deliver a runnable GenLayer milestone with contract logic, tests, frontend integration, deployment instructions, and evidence that the milestone was used end-to-end.",
  8500,
  5000,
  0
]
```

5. Deploy. `8500 >= 5000 >= 0` is valid. A release below the revision value, a negative reject value, or a release above 10000 is rejected by the constructor.

## Call

From the repository root:

```bash
python3 -m http.server 8000
```

Open http://127.0.0.1:8000/app/. The page builds constructor JSON and `submit_milestone` arguments. Use **Copy constructor** and **Copy submit_milestone** for the exact JSON. The hash is SHA-256 of the evidence JSON (the five checklist fields and `notes`). The same checklist and notes always produce the same hash. A hand-written sample will not match unless it is that same JSON text.

Then call `latest_verdict` and `progress` in Studio to read what was stored.

The contract checks the verdict shape and the release thresholds. It does not recompute the hash or the pre-score. A live result is whatever that Studio validator set agrees on. This repository does not record one.
