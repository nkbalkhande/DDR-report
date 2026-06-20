"""Prompt loading and rendering.

Prompts live as Python modules under ``prompts/`` (each exposing a module-level
``prompt`` string) and are registered in ``prompts.PROMPTS``. Placeholders use
``{placeholder}`` style and are substituted by :meth:`PromptLibrary.render`.
"""
from __future__ import annotations

from prompts import PROMPTS


class PromptLibrary:
    """Renders named prompt templates from the ``prompts`` registry."""

    def __init__(self, registry: dict[str, str] | None = None) -> None:
        self.registry = registry or PROMPTS

    def _load(self, name: str) -> str:
        # Accept either a bare name ("final_ddr_generation") or a legacy
        # ".txt"/".py" suffix for convenience.
        key = name.rsplit(".", 1)[0] if name.endswith((".txt", ".py")) else name
        try:
            return self.registry[key]
        except KeyError as exc:
            raise KeyError(f"Prompt template not found: {key!r}") from exc

    def render(self, name: str, **kwargs: str) -> str:
        """Load template ``name`` and substitute ``{placeholder}`` values.

        Only known placeholders are replaced, so stray braces in the evidence
        JSON are left untouched.
        """
        template = self._load(name)
        for key, value in kwargs.items():
            template = template.replace("{" + key + "}", value)
        return template
