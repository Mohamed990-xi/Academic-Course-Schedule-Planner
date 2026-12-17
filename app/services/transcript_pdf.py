"""Compatibility entry point for the transcript export service."""
from app.adapters.pdf_adapter import pdf_exporter


def transcript_pdf(data):
    return pdf_exporter().export_transcript(data)
