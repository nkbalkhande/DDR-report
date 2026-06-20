"""Property-level DDR summary prompt (reduce step of the scatter-gather reasoner).

Produces the overall property issue summary and additional notes from a compact
digest of every area. This runs concurrently with the per-area calls because it
depends only on the deterministic evidence digest, not on the per-area prose.

The placeholder ``{digest_json}`` is substituted by the
:class:`~app.llm.prompts.PromptLibrary` at render time.
"""

prompt = """\
You are a senior building-diagnostics engineer writing the property-level summary
of a Detailed Damage Report (DDR). You are given a compact DIGEST of every area's
fused inspection + thermal evidence.

YOUR JOB: emit a single JSON object summarizing the property as a whole. You are
reasoning and summarizing ONLY.

ABSOLUTE RULES:
1. NEVER invent facts. Only summarize what the digest contains.
2. If a value is unknown, use the literal string "Not Available". Do NOT estimate.
3. "property_issue_summary" is a concise paragraph describing the overall condition
   and the most significant issues across areas.
4. "additional_notes" captures cross-cutting caveats (e.g. unattributed findings);
   use an empty string if there is nothing to add.

OUTPUT: Return ONLY a single JSON object with EXACTLY these keys:
{
  "property_issue_summary": string,
  "additional_notes": string
}
No markdown, no commentary, no code fences.

DDR SUMMARY TASK - AREA DIGEST:
{digest_json}
"""
