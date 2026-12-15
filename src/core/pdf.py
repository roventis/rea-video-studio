"""Native PDF export of report.md via Qt — no browser engine involved.

Upstream `rea-video pdf` drives Chrome/Edge; this app deliberately does not.
"""
from __future__ import annotations

from pathlib import Path


def export_pdf(report_md: Path, pdf_path: Path) -> Path:
    from PySide6.QtGui import QPageLayout, QPageSize, QTextDocument
    from PySide6.QtPrintSupport import QPrinter

    text = Path(report_md).read_text(encoding="utf-8", errors="replace")
    doc = QTextDocument()
    doc.setMarkdown(text)
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(pdf_path))
    printer.setPageLayout(QPageLayout(
        QPageSize(QPageSize.PageSizeId.A4),
        QPageLayout.Orientation.Portrait,
        QPageLayout().margins()))
    doc.print_(printer)
    return pdf_path
