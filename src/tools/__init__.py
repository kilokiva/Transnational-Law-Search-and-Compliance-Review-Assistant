from .legal_search import legal_search
from .document_analysis import document_analysis, pdf_to_text, word_to_text
from .quality_control import quality_control
from .industry_templates import get_industry_template, list_available_templates, generate_compliance_checklist

__all__ = [
    "legal_search",
    "document_analysis",
    "pdf_to_text",
    "word_to_text",
    "quality_control",
    "get_industry_template",
    "list_available_templates",
    "generate_compliance_checklist"
]
