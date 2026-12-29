"""The labels of the layout, which is only known in English. Another wording at any of these places changes the meaning."""

from deterministic_parser.schema import Label

COMPANY = Label("company", "Company info")
BILLING = Label("billing", "Billing info")
INVOICE = Label("invoice number", "Invoice")
# The code of the currency follows in brackets.
HEADLINE = Label("total at the top", "Total")
PAID = Label("payment method", "Paid via")
DESCRIPTION = Label("description", "Description")
AMOUNT = Label("amount", "Total")
SUBTOTAL = Label("subtotal", "Subtotal:")
# The rate follows in brackets.
TAX = Label("tax", "Sales tax")
TOTAL = Label("total", "Total:")
SUPPORT = Label("support", "Contact support:")

# Nobody writes these in a name, an address or the name of a product.
CLEAR_LABELS = (COMPANY, BILLING, SUBTOTAL, TAX, TOTAL, SUPPORT)
# Nor these in a name or an address.
BLOCK_LABELS = (*CLEAR_LABELS, PAID)
LABELS = (*CLEAR_LABELS, INVOICE, HEADLINE, PAID, DESCRIPTION, AMOUNT)
