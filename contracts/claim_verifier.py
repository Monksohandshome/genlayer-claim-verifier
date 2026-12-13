# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""
ClaimVerifier — a GenLayer Intelligent Contract that fact-checks a claim
against a public web source and stores the verdict on-chain.

How it works
------------
1. Anyone calls ``verify_claim(claim, source_url)``.
2. The leader validator fetches the source page (``gl.nondet.web.render``)
   and asks an LLM (``gl.nondet.exec_prompt``) whether the page supports,
   refutes, or does not settle the claim.
3. Every other validator independently re-runs the same fetch + prompt and
   compares only the verdict field (partial field matching, per the
   Equivalence Principle). The free-text reason is stored but not compared,
   because two LLMs will word it differently.
4. If validators agree on the verdict, the claim, source, verdict and
   reason are stored permanently and can be read back with ``get_claim``.

Verdicts: "supported", "refuted", "insufficient_evidence".
"""

from dataclasses import dataclass

from genlayer import *
import genlayer.gl.vm as glvm


@allow_storage
@dataclass
class ClaimRecord:
    id: str
    claim: str
    source_url: str
    verdict: str
    reason: str
    submitter: str


class ClaimVerifier(gl.Contract):
    claims: TreeMap[str, ClaimRecord]
    claim_count: u256

    def __init__(self):
        self.claim_count = u256(0)

    # ── internal: fetch source + ask the LLM ─────────────────────────────

    def _judge_claim(self, claim: str, source_url: str) -> dict:
        def leader_fn() -> dict:
            web_data = gl.nondet.web.render(source_url, mode="text")
            # Keep the prompt bounded; the first part of a page is usually
            # where the relevant statement lives.
            excerpt = web_data[:8000]

            task = f"""
You are a careful fact-checker. Decide whether the web page content below
supports or refutes the claim, using ONLY the page content as evidence.
Do not use outside knowledge. If the page does not clearly settle the
claim, say so.

Claim:
{claim}

Web page content (from {source_url}):
{excerpt}

Respond in JSON:
{{
    "verdict": str, // exactly one of "supported", "refuted", "insufficient_evidence"
    "reason": str   // one or two sentences citing what the page says
}}
It is mandatory that you respond only using the JSON format above,
nothing else. Don't include any other words or characters,
your output must be only JSON without any formatting prefix or suffix.
This result should be perfectly parsable by a JSON parser without errors.
"""
            result = gl.nondet.exec_prompt(task, response_format="json")
            verdict = str(result.get("verdict", "")).strip().lower()
            if verdict not in ("supported", "refuted", "insufficient_evidence"):
                verdict = "insufficient_evidence"
            reason = str(result.get("reason", "")).strip()[:500]
            return {"verdict": verdict, "reason": reason}

        def validator_fn(leader_result) -> bool:
            if not isinstance(leader_result, glvm.Return):
                return False
            try:
                mine = leader_fn()
            except Exception:
                return False
            # Partial field matching: validators must agree on the verdict.
            # The reason text is stored, not compared.
            return leader_result.calldata["verdict"] == mine["verdict"]

        return glvm.run_nondet_unsafe(leader_fn, validator_fn)

    # ── public write ─────────────────────────────────────────────────────

    @gl.public.write
    def verify_claim(self, claim: str, source_url: str) -> str:
        """Fact-check ``claim`` against ``source_url`` and store the verdict.

        Returns the claim id (a decimal string, starting at "0").
        """
        claim = claim.strip()
        source_url = source_url.strip()
        if not claim:
            raise Exception("Claim must not be empty")
        if not (source_url.startswith("https://") or source_url.startswith("http://")):
            raise Exception("Source URL must start with http:// or https://")

        judged = self._judge_claim(claim, source_url)

        claim_id = str(int(self.claim_count))
        self.claims[claim_id] = ClaimRecord(
            id=claim_id,
            claim=claim,
            source_url=source_url,
            verdict=judged["verdict"],
            reason=judged["reason"],
            submitter=gl.message.sender_address.as_hex,
        )
        self.claim_count = u256(int(self.claim_count) + 1)
        return claim_id

    # ── public views ─────────────────────────────────────────────────────

    @gl.public.view
    def get_claim(self, claim_id: str) -> dict:
        if claim_id not in self.claims:
            raise Exception("Claim not found")
        record = self.claims[claim_id]
        return {
            "id": record.id,
            "claim": record.claim,
            "source_url": record.source_url,
            "verdict": record.verdict,
            "reason": record.reason,
            "submitter": record.submitter,
        }

    @gl.public.view
    def get_claim_count(self) -> int:
        return int(self.claim_count)

    @gl.public.view
    def get_all_claims(self) -> dict:
        return {
            claim_id: {
                "id": record.id,
                "claim": record.claim,
                "source_url": record.source_url,
                "verdict": record.verdict,
                "reason": record.reason,
                "submitter": record.submitter,
            }
            for claim_id, record in self.claims.items()
        }
