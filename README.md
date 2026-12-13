# ClaimVerifier — GenLayer Intelligent Contract

An Intelligent Contract that fact-checks a claim against a public web source
and stores the verdict on-chain. It uses the two capabilities that make
GenLayer contracts "intelligent": **web access** and **LLM calls**, with
consensus reached through the **Equivalence Principle**.

## What it does

1. Anyone calls `verify_claim(claim, source_url)`.
2. The leader validator fetches the source page with
   `gl.nondet.web.render(url, mode="text")` and asks an LLM
   (`gl.nondet.exec_prompt`, JSON response) whether the page **supports**,
   **refutes**, or **does not settle** the claim — using only the page as
   evidence.
3. Every other validator independently re-runs the same fetch + prompt and
   compares only the **verdict** field (partial field matching via
   `gl.vm.run_nondet_unsafe`). The free-text reason is stored but not
   compared, because two LLMs word it differently.
4. On agreement, the claim, source URL, verdict, reason and submitter are
   stored permanently and readable via `get_claim(claim_id)`.

Verdicts: `supported`, `refuted`, `insufficient_evidence`.

## Contract API

| Method | Type | Description |
|---|---|---|
| `verify_claim(claim: str, source_url: str) -> str` | write | Fact-check a claim against a source page; returns the claim id |
| `get_claim(claim_id: str) -> dict` | view | Read one stored verdict |
| `get_claim_count() -> int` | view | Number of claims verified so far |
| `get_all_claims() -> dict` | view | All stored verdicts |

Constructor takes **no arguments**.

## Deploy (GenLayer Studio)

1. Open [studio.genlayer.com](https://studio.genlayer.com) (Studio / Studio
   Next) and connect your wallet. For Bradbury testnet, select the Bradbury
   network in Studio/your wallet first (Chain ID 4221); get test GEN from
   [testnet-faucet.genlayer.foundation](https://testnet-faucet.genlayer.foundation)
   if needed.
2. Left sidebar → **Contracts** → **+ New Contract** → **Add From File** →
   select `contracts/claim_verifier.py` from this repo.
3. Open the file, click **Run and Debug** (play icon).
4. Constructor inputs: none. Click **Deploy** and approve the transaction in
   your wallet.
5. Wait until the deployment finalizes, then copy the **contract address**
   and deploy transaction hash.

## Try it

After deploying, call `verify_claim` from the Run and Debug panel, e.g.:

- claim: `GenLayer Intelligent Contracts can access the web and call LLMs`
- source_url: `https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle`

Then call `get_claim` with the returned id (`"0"` for the first claim) to
read the stored verdict and reason.

## Notes / limitations

- The verdict is only as good as the source page: the contract judges the
  claim **against that page**, not against ground truth.
- Page content is truncated to the first 8,000 characters for the prompt.
- Validators must agree on the verdict; if they cannot, the transaction
  goes undetermined and no state is stored — just retry.

Built for the GenLayer Portal Builder contribution (Intelligent Contracts).
Contract patterns follow the official
[genlayer-project-boilerplate](https://github.com/genlayerlabs/genlayer-project-boilerplate)
(`football_bets.py`, `PatternTest.py`) and the
[Equivalence Principle docs](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle).
