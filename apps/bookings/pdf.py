"""The confirmation PDF, in the active language, with shaped Arabic."""

from pathlib import Path

from django.conf import settings
from django.utils.translation import get_language
from django.utils.translation import gettext as _
from fpdf import FPDF

from apps.bookings.presentation import confirmation_rows
from apps.core.models import HotelProfile
from apps.core.templatetags.alma import tr

FONTS = Path(settings.BASE_DIR) / "assets" / "fonts"
ESPRESSO, WARMGRAY, SAND = (51, 43, 38), (112, 102, 92), (216, 201, 181)
LABEL_WIDTH = 55


def confirmation_pdf(booking):
    """Return the PDF as bytes."""
    rtl = (get_language() or "").startswith("ar")
    near = "R" if rtl else "L"  # the side a line starts on
    profile = HotelProfile.objects.filter(pk=1).first()

    pdf = FPDF(format="A4")
    pdf.set_margins(18, 18, 18)
    pdf.add_font("plex", "", FONTS / "IBMPlexSansArabic-Regular.ttf")
    pdf.add_font("plex", "B", FONTS / "IBMPlexSansArabic-Bold.ttf")
    pdf.set_text_shaping(True)
    pdf.set_title(f"ALMA {booking.reference}")
    pdf.add_page()

    def line(text, size=11, style="", color=ESPRESSO, height=7):
        pdf.set_font("plex", style, size)
        pdf.set_text_color(*color)
        pdf.multi_cell(0, height, text, align=near, new_x="LMARGIN", new_y="NEXT")

    def rule():
        pdf.ln(3)
        pdf.set_draw_color(*SAND)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(3)

    if profile:
        line(tr(profile, "name"), 18, "B", height=10)
    line(_("Booking Confirmation"), 14, "B", height=9)
    rule()

    value_width = pdf.epw - LABEL_WIDTH
    label_x = pdf.w - pdf.r_margin - LABEL_WIDTH if rtl else pdf.l_margin
    value_x = pdf.l_margin if rtl else pdf.l_margin + LABEL_WIDTH
    for label, value in confirmation_rows(booking):
        pdf.set_font("plex", "", 11)
        top = pdf.get_y()
        if top > pdf.h - 45:
            pdf.add_page()
            top = pdf.get_y()
        pdf.set_text_color(*WARMGRAY)
        pdf.set_xy(label_x, top)
        pdf.multi_cell(LABEL_WIDTH, 7, label, align=near)
        label_end = pdf.get_y()
        pdf.set_text_color(*ESPRESSO)
        pdf.set_xy(value_x, top)
        pdf.multi_cell(value_width, 7, value, align=near)
        pdf.set_y(max(label_end, pdf.get_y()))
    rule()

    if profile:
        for text in (tr(profile, "address"), profile.phone, profile.email):
            line(text, 10, color=WARMGRAY, height=6)
    line(_("Demo booking for a fictional hotel. No real money was processed."), 9, color=WARMGRAY)
    return bytes(pdf.output())
