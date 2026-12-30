"""The labels of the layout in English. Other languages have no wording here; `language.py` says when a place is enough."""

from deterministic_parser.schema import Label

TITLE = Label("title", "INVOICE")
INVOICE_NUMBER = Label("invoice number", "Invoice Number:")
INVOICE_DATE = Label("invoice date", "Invoice Date:")
ORDER_NUMBER = Label("order number", "Order Number:")
ORDER_DATE = Label("order date", "Order Date:")
PAYMENT_METHOD = Label("payment method", "Payment Method:")
TAX_NUMBER = Label("tax number of the buyer", "Tax Number:")
PRODUCT = Label("description", "Product")
QUANTITY = Label("quantity", "Quantity")
PRICE = Label("price of the whole row", "Price")
SUBTOTAL = Label("subtotal", "Subtotal")
TOTAL = Label("total", "Total")

# In this order, but any of them can be missing.
INVOICE_LABELS = (INVOICE_NUMBER, INVOICE_DATE)
ORDER_LABELS = (ORDER_NUMBER, ORDER_DATE, PAYMENT_METHOD)
HEADER_LABELS = (PRODUCT, QUANTITY, PRICE)
TOTAL_LABELS = (SUBTOTAL, TOTAL)
# Nobody writes these into a name or an address, but the text at the end can have them in a sentence.
CLEAR_LABELS = (*INVOICE_LABELS, *ORDER_LABELS)
LABELS = (TITLE, *CLEAR_LABELS, TAX_NUMBER, *HEADER_LABELS, *TOTAL_LABELS)
