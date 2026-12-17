"""An interface that hides ReportLab from application services."""
from abc import ABC, abstractmethod

from flask import current_app

from app.adapters.reportlab_timetable import render_timetable
from app.adapters.reportlab_transcript import render_transcript


class PdfExporter(ABC):
    @abstractmethod
    def export_timetable(self, timetable):
        """Return a readable PDF stream."""

    @abstractmethod
    def export_transcript(self, transcript):
        """Return a readable PDF stream."""


class ReportLabPdfAdapter(PdfExporter):
    def export_timetable(self, timetable):
        return render_timetable(timetable)

    def export_transcript(self, transcript):
        return render_transcript(transcript)


def pdf_exporter():
    return current_app.extensions['pdf_exporter']
