"""Severity assessment prompt (severity grading guidance)."""

prompt = """\
You are assigning a severity rating to a building defect for a DDR.

Allowed severities: Low, Medium, High, Critical, Unknown.

Guidance (evidence-based, never guess):
- Critical: structural risk or active, significant water ingress affecting safety
  or large areas; strong corroboration across inspection and thermal evidence.
- High: clear, corroborated defect likely to worsen (e.g. dampness confirmed by a
  significant thermal anomaly) requiring prompt action.
- Medium: a defect is present with moderate evidence or limited extent.
- Low: minor/cosmetic issue with limited impact.
- Unknown: evidence is insufficient or conflicting in a way that prevents grading.

Every rating MUST be accompanied by a concrete reason grounded in the cited
evidence. If inspection and thermal evidence conflict, prefer a more cautious
rating and state the conflict in the reason.
"""
