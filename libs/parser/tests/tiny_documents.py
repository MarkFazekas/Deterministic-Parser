"""The documents that the tiny schemas read."""

from made_pdfs import make_pdf, write

INVOICE = b"".join(
    (
        write(50, 60, "INVOICE", 20),
        write(50, 90, "Acme Ltd - office supplies"),
        write(50, 120, "Invoice number"),
        write(300, 120, "Bill to"),
        write(50, 135, "A-17"),
        write(300, 135, "Example Buyer Inc."),
        write(300, 150, "1 Sample Street"),
        write(50, 220, "Paper, white"),
        write(500, 220, "31.665"),
        write(50, 240, "Ink"),
        write(500, 240, "8.00"),
        write(50, 420, "Subtotal"),
        write(500, 420, "39.67"),
        write(50, 440, "Total"),
        write(500, 440, "39.67"),
        write(50, 720, "Please pay within 15 days."),
    )
)
STATEMENT = (
    b"".join(
        (
            write(50, 60, "River Bank", 20),
            write(50, 90, "Account statement 1234-5678"),
            write(50, 170, "Date"),
            write(150, 170, "Text"),
            write(500, 170, "Amount"),
            write(50, 190, "2026-01-02"),
            write(150, 190, "Rent"),
            write(500, 190, "-900.00"),
            write(280, 800, "Page 1 of 2"),
        )
    ),
    b"".join(
        (
            write(50, 170, "Date"),
            write(150, 170, "Text"),
            write(500, 170, "Amount"),
            write(50, 190, "2026-01-05"),
            write(150, 190, "Salary"),
            write(500, 190, "2500.00"),
            write(280, 800, "Page 2 of 2"),
        )
    ),
)
TERMS = (
    b"".join(
        (
            write(50, 60, "Terms and Conditions", 24),
            write(50, 100, "1. Delivery", 14),
            write(50, 120, "We deliver on working days:"),
            write(50, 135, "\N{BULLET} by post"),
            write(50, 150, "\N{BULLET} by courier"),
        )
    ),
    b"".join((write(50, 60, "2. Payment", 14), write(50, 80, "Payment is due at once."))),
)
INVOICE_PDF = make_pdf(INVOICE)
STATEMENT_PDF = make_pdf(*STATEMENT)
TERMS_PDF = make_pdf(*TERMS)
