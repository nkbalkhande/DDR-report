"""LLM reasoning layer.

The LLM is used ONLY for reasoning/summarization over the deterministically-fused
evidence model, and is constrained to emit schema-validated JSON. The provider is
abstracted so it can be swapped without touching business logic.
"""
from app.llm.client import LangChainLLMClient, LLMClient, get_llm_client
from app.llm.prompts import PromptLibrary
from app.llm.reasoner import DDRReasoner
from app.llm.structured_output import parse_json_response
from app.llm.validators import validate_ddr_payload

__all__ = [
    "LLMClient",
    "LangChainLLMClient",
    "get_llm_client",
    "PromptLibrary",
    "DDRReasoner",
    "parse_json_response",
    "validate_ddr_payload",
]
