"""The labels of the layout in English and German."""

from deterministic_parser.schema import Label

# spell-checker:disable -- the layout is also printed in German
TAX_NUMBER = Label("tax number of the seller", "Tax number:", "Steuernummer:")
VAT_ID = Label("VAT ID", "VAT ID", "VAT ID:", "Umsatzsteuer-IdNr.", "Umsatzsteuer-IdNr.:")
SHOP = Label("shop", "Payment provider and licensed reseller of", "Zahlungsanbieter und lizenzierter Händler von")
TITLE = Label("title", "Invoice", "Rechnung")
CANCELLATION = Label("title of a cancellation", "Cancellation invoice", "Stornorechnung")
INVOICE_NUMBER = Label("invoice number", "Invoice No:", "Invoice NO:", "Rechnungsnr.:", "Rechnungsnummer:")
INVOICE_DATE = Label("invoice date", "Invoice Date:", "Rechnungsdatum:")
CANCELLED_NUMBER = Label(
    "number of the cancelled invoice",
    "Cancellation invoice for invoice no.",
    "Stornorechnung für Rechnung Nr.",
)
CANCELLED_DATE = Label("date of the cancelled invoice", "dated", "vom")
CUSTOMER_ID = Label("customer ID", "Customer ID:", "Customer id:", "Kunden-ID:")
CUSTOMER_EMAIL = Label("customer email", "Customer email:", "Kunden-E-Mail:", "Kunden E-Mail:")

POSITION = Label("position", "Pos")
DESCRIPTION = Label("description", "Description", "Bezeichnung")
QUANTITY = Label("quantity", "Qty", "Anz.")
NET_PRICE = Label("net price", "Net unit price", "Stückpreis Netto")
VAT_RATE = Label("VAT rate", "Vat %", "USt. %")
GROSS_PRICE = Label("gross price", "Gross unit price", "Stückpreis Brutto")
ROW_TOTAL = Label("row total", "Total gross", "Bruttopreis", "Gesamt Brutto")

TOTAL = Label("total", "Total", "Total:", "Gesamt")
NET_SUM = Label("net sum", "Subtotal Net", "Nettosumme")
VAT_SUM = Label("VAT", "VAT", "USt.")
VAT_TOTAL = Label("VAT total", "Vat total", "USt. Gesamt")

PAYMENT = Label("payment details", "Payment details", "Details der Zahlung")
UPDATED = Label("last change of the payment", "time updated", "Zuletzt geändert")
RECEIVED = Label("date of the payment", "Received payment:", "Zahlungseingang:")
TRANSACTION = Label("transaction ID", "Transaction ID:", "Transaktions-ID:")
METHOD = Label("payment method", "Payment method:", "Zahlungsart", "Zahlungsart:")
BANK = Label("bank details", "Bank Details:", "Bankverbindung:")
RECIPIENT = Label("recipient", "Recipient:", "Empfänger:")
IBAN = Label("IBAN", "IBAN")
BIC = Label("BIC", "BIC")
STATUS = Label("payment status", "Payment status:", "Zahlungsstatus:")
# spell-checker:enable

LABELS = (
    *(TAX_NUMBER, VAT_ID, SHOP, TITLE, CANCELLATION, INVOICE_NUMBER, INVOICE_DATE, CANCELLED_NUMBER, CANCELLED_DATE),
    *(CUSTOMER_ID, CUSTOMER_EMAIL),
    *(POSITION, DESCRIPTION, QUANTITY, NET_PRICE, VAT_RATE, GROSS_PRICE, ROW_TOTAL),
    *(TOTAL, NET_SUM, VAT_SUM, VAT_TOTAL),
    *(PAYMENT, UPDATED, RECEIVED, TRANSACTION, METHOD, BANK, RECIPIENT, IBAN, BIC, STATUS),
)
# Those that stand on a line above the table, with other text behind them.
INLINE_LABELS = (
    *(TAX_NUMBER, VAT_ID, SHOP, INVOICE_NUMBER, INVOICE_DATE),
    *(CANCELLED_NUMBER, CUSTOMER_ID, CUSTOMER_EMAIL),
)
# Those that stand beside a text on the payment page, or in front of it.
PAYMENT_LABELS = (
    *(RECEIVED, TRANSACTION, METHOD, BANK, RECIPIENT, IBAN, BIC, STATUS),
    *(CUSTOMER_ID, CUSTOMER_EMAIL, INVOICE_NUMBER, INVOICE_DATE),
)
