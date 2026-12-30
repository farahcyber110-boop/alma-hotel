"""Stage 01 gate: prove Arabic shaping with mixed digits before the confirmation PDF is built."""

from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from fpdf import FPDF

from apps.core.bidi import ltr

FONTS = Path(settings.BASE_DIR) / "assets" / "fonts"

LINES = [
    ("تأكيد الحجز — عيّنة تجريبية", "B", 18),
    (f"رقم الحجز: {ltr('ALMA-7K3Q9X')}", "", 13),
    ("الغرفة: غرفة كلاسيك (2 ضيوف، 32 م²)", "", 13),
    (f"من {ltr('2027-03-10')} إلى {ltr('2027-03-14')} — 4 ليالٍ", "", 13),
    (f"المجموع الفرعي: {ltr('340.000 JOD')}", "", 13),
    (f"خصم «أقم مدة أطول» {ltr('15%')}: {ltr('-51.000 JOD')}", "", 13),
    (f"الإجمالي المستحق في الفندق: {ltr('289.000 JOD')}", "B", 14),
    (f"الهاتف: {ltr('+962 7X XXX XXXX')}", "", 13),
]


class Command(BaseCommand):
    help = "Render a one-page Arabic PDF sample."

    def add_arguments(self, parser):
        parser.add_argument("output", nargs="?", default="output/arabic_sample.pdf")

    def handle(self, *args, output, **options):
        pdf = FPDF(format="A4")
        pdf.add_font("plex", "", FONTS / "IBMPlexSansArabic-Regular.ttf")
        pdf.add_font("plex", "B", FONTS / "IBMPlexSansArabic-Bold.ttf")
        pdf.set_text_shaping(True)
        pdf.add_page()
        for text, style, size in LINES:
            pdf.set_font("plex", style, size)
            pdf.multi_cell(0, 10, text, align="R", new_x="LMARGIN", new_y="NEXT")
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        pdf.output(str(path))
        self.stdout.write(self.style.SUCCESS(f"Wrote {path}"))
