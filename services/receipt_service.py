
import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)


logger = logging.getLogger(__name__)


def safe_text(value, default="Not provided"):
    """Safely convert a value into displayable PDF text."""

    if value is None or str(value).strip() == "":
        return default

    return escape(str(value))


def format_currency(value):
    """Format a monetary amount in Kenyan Shillings."""

    try:
        amount = Decimal(str(value))

        if not amount.is_finite():
            raise ValueError("Invalid monetary amount.")

        return f"KES {amount:,.2f}"

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("The booking contains an invalid payment amount.")


def generate_payment_receipt(booking):
    """
    Generate an in-memory PDF payment receipt.

    Only successfully paid bookings are eligible.

    Returns:
        BytesIO: Generated PDF file.

    Raises:
        ValueError: If the booking is not paid or its data is invalid.
    """

    if booking is None:
        raise ValueError("Booking not found.")

    if booking.payment_status != "paid":
        raise ValueError(
            "A receipt can only be generated for a successfully paid booking."
        )

    if not booking.payment_method:
        raise ValueError("Payment method is missing.")

    payment_reference = (
        getattr(booking, "payment_receipt", None)
        or booking.payment_id
    )

    if not payment_reference:
        raise ValueError("Payment transaction reference is missing.")

    car = booking.car
    user = booking.user

    if car is None:
        raise ValueError("Vehicle details are unavailable.")

    if user is None:
        raise ValueError("Customer details are unavailable.")

    amount = format_currency(booking.total_price)

    customer_name = (
        getattr(user, "name", None)
        or getattr(user, "username", None)
        or getattr(user, "email", None)
        or "Customer"
    )

    customer_email = getattr(user, "email", None)

    vehicle_name = " ".join(
        str(value).strip()
        for value in (
            getattr(car, "name", None),
            getattr(car, "brand", None),
            getattr(car, "model", None),
        )
        if value and str(value).strip()
    )

    if not vehicle_name:
        vehicle_name = "Vehicle"

    pickup_date = booking.pickup_date.strftime("%d %B %Y")
    return_date = booking.return_date.strftime("%d %B %Y")

    payment_method = str(booking.payment_method).upper()

    generated_at = datetime.now().strftime(
        "%d %B %Y, %I:%M %p"
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title=f"RideNova Payment Receipt - Booking {booking.id}",
        author="RideNova Car Rental",
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="RideNovaTitle",
            parent=styles["Title"],
            fontSize=25,
            leading=30,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#14213D"),
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReceiptSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=15,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#14213D"),
            spaceBefore=12,
            spaceAfter=8,
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallText",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#475569"),
        )
    )

    styles.add(
        ParagraphStyle(
            name="AmountText",
            parent=styles["Normal"],
            fontSize=17,
            leading=22,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#15803D"),
        )
    )

    story = []

    # --------------------------------------------------
    # HEADER
    # --------------------------------------------------

    story.append(
        Paragraph("RideNova", styles["RideNovaTitle"])
    )

    story.append(
        Paragraph(
            "CAR RENTAL PAYMENT RECEIPT",
            styles["ReceiptSubtitle"],
        )
    )

    story.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=colors.HexColor("#CBD5E1"),
            spaceBefore=5,
            spaceAfter=15,
        )
    )

    # --------------------------------------------------
    # RECEIPT DETAILS
    # --------------------------------------------------

    receipt_details = [
        [
            Paragraph("<b>Receipt Number</b>", styles["Normal"]),
            Paragraph(
                safe_text(payment_reference),
                styles["Normal"],
            ),
        ],
        [
            Paragraph("<b>Booking Reference</b>", styles["Normal"]),
            Paragraph(f"RN-{booking.id:06d}", styles["Normal"]),
        ],
        [
            Paragraph("<b>Payment Method</b>", styles["Normal"]),
            Paragraph(safe_text(payment_method), styles["Normal"]),
        ],
        [
            Paragraph("<b>Payment Status</b>", styles["Normal"]),
            Paragraph(
                '<font color="#15803D"><b>PAID</b></font>',
                styles["Normal"],
            ),
        ],
        [
            Paragraph("<b>Receipt Generated</b>", styles["Normal"]),
            Paragraph(generated_at, styles["Normal"]),
        ],
    ]

    details_table = Table(
        receipt_details,
        colWidths=[55 * mm, 105 * mm],
    )

    details_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F5F9")),
            ("BACKGROUND", (1, 0), (1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ])
    )

    story.append(details_table)

    # --------------------------------------------------
    # CUSTOMER DETAILS
    # --------------------------------------------------

    story.append(
        Paragraph("Customer Details", styles["SectionHeading"])
    )

    customer_details = [
        [
            Paragraph("<b>Customer</b>", styles["Normal"]),
            Paragraph(
                safe_text(customer_name),
                styles["Normal"],
            ),
        ],
        [
            Paragraph("<b>Email</b>", styles["Normal"]),
            Paragraph(
                safe_text(customer_email),
                styles["Normal"],
            ),
        ],
    ]

    customer_table = Table(
        customer_details,
        colWidths=[55 * mm, 105 * mm],
    )

    customer_table.setStyle(
        TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ])
    )

    story.append(customer_table)

    # --------------------------------------------------
    # VEHICLE AND RENTAL DETAILS
    # --------------------------------------------------

    story.append(
        Paragraph("Rental Details", styles["SectionHeading"])
    )

    rental_details = [
        [
            Paragraph("<b>Vehicle</b>", styles["Normal"]),
            Paragraph(
                safe_text(vehicle_name),
                styles["Normal"],
            ),
        ],
        [
            Paragraph("<b>Pickup Date</b>", styles["Normal"]),
            Paragraph(pickup_date, styles["Normal"]),
        ],
        [
            Paragraph("<b>Return Date</b>", styles["Normal"]),
            Paragraph(return_date, styles["Normal"]),
        ],
        [
            Paragraph("<b>Booking Status</b>", styles["Normal"]),
            Paragraph(
                safe_text(booking.status).upper(),
                styles["Normal"],
            ),
        ],
    ]

    rental_table = Table(
        rental_details,
        colWidths=[55 * mm, 105 * mm],
    )

    rental_table.setStyle(
        TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F8FAFC")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9),
            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ])
    )

    story.append(rental_table)

    # --------------------------------------------------
    # TOTAL PAID
    # --------------------------------------------------

    story.append(Spacer(1, 18))

    amount_table = Table(
        [
            [
                Paragraph(
                    "<b>TOTAL AMOUNT PAID</b>",
                    styles["Normal"],
                ),
                Paragraph(
                    f"<b>{amount}</b>",
                    styles["AmountText"],
                ),
            ]
        ],
        colWidths=[80 * mm, 80 * mm],
    )

    amount_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F0FDF4")),
            ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#86EFAC")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ])
    )

    story.append(amount_table)

    # --------------------------------------------------
    # FOOTER
    # --------------------------------------------------

    story.append(Spacer(1, 25))

    story.append(
        Paragraph(
            "<b>Thank you for choosing RideNova!</b>",
            ParagraphStyle(
                name="ThankYou",
                parent=styles["Normal"],
                alignment=TA_CENTER,
                fontSize=12,
                textColor=colors.HexColor("#14213D"),
            ),
        )
    )

    story.append(Spacer(1, 6))

    story.append(
        Paragraph(
            "This document is a payment receipt generated by RideNova. "
            "Please retain it for your records.",
            ParagraphStyle(
                name="FooterNote",
                parent=styles["SmallText"],
                alignment=TA_CENTER,
            ),
        )
    )

    try:
        document.build(story)
        buffer.seek(0)

        logger.info(
            "PDF receipt generated for booking %s",
            booking.id,
        )

        return buffer

    except Exception:
        buffer.close()

        logger.exception(
            "PDF receipt generation failed for booking %s",
            booking.id,
        )

        raise
