# Draft Notes — GenLayer Portal contribution (Intelligent Contracts)

Evidence URL: https://github.com/Monksohandshome/genlayer-claim-verifier

Notes (paste into the form, fill in network + address after deploying):

> Built and deployed ClaimVerifier, an Intelligent Contract that fact-checks
> a claim against a public web source and stores the verdict on-chain.
> `verify_claim(claim, source_url)` fetches the source page with
> `gl.nondet.web.render`, asks an LLM via `gl.nondet.exec_prompt` whether the
> page supports, refutes, or does not settle the claim, and validators reach
> consensus by independently re-running the fetch + prompt and comparing the
> verdict field (partial field matching under the Equivalence Principle).
> Verdict, reason, source and submitter are stored and readable via
> `get_claim`. Deployed on [Bradbury / Studio Next] at address [0x...].
> Repo includes the contract source, deployment steps, and usage examples.
