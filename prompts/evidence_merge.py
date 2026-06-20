"""Evidence merge prompt (documents the per-area merge intent)."""

prompt = """\
You are merging inspection and thermal evidence for a single AREA into one
consolidated observation.

NOTE: Deduplication, conflict detection and area mapping are performed
deterministically in code (app/fusion/*). This prompt documents the merge intent
used by the final DDR generation step.

GOAL: produce ONE coherent observation per area that:
- fuses visual (inspection) and thermal evidence into a single statement,
- does NOT repeat the same issue multiple times,
- explicitly notes any conflict between sources,
- never introduces facts absent from the evidence.

Example (good):
  "Visible skirting dampness corroborated by a thermal cold anomaly, indicating
   probable moisture intrusion at the lower wall."

Example (bad — repetitive):
  "Skirting dampness. Thermal cold spot. Cold anomaly. Moisture. Dampness."
"""
