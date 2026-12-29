"""The labels of the layout, which are always in English."""

from deterministic_parser.schema import Label

INVOICE = Label("title of an invoice", "Invoice")
CREDIT_INVOICE = Label("title of a credit invoice", "Credit invoice")
SHIP_TO = Label("recipient", "Ship to")
# It can also stand in brackets behind the name of the buyer.
TAX_NUMBER = Label("tax number", "Tax ID:", "VAT Number:", "(Tax ID", "(Tax ID:", "(VAT Number", "(VAT Number:")
ORDER_NUMBER = Label("order number", "Order number:")
INVOICE_NUMBER = Label("invoice number", "Invoice number:")
INVOICE_DATE = Label("invoice date", "Invoice date:")
ORDER_DATE = Label("order date", "Order date:")
PAYMENT_METHOD = Label("payment method", "Payment Method:")
SHIPPING_METHOD = Label("shipping method", "Shipping method:")
ORIGINAL_INVOICE = Label("original invoice number", "Credit invoice for:")
# They are printed in this order. A line disappears when it is empty.
DETAILS = (
    ORDER_NUMBER,
    INVOICE_NUMBER,
    INVOICE_DATE,
    ORDER_DATE,
    PAYMENT_METHOD,
    SHIPPING_METHOD,
    ORIGINAL_INVOICE,
)
PRODUCT = Label("product", "Product")
QUANTITY = Label("quantity", "Qty")
PRICE = Label("price", "Price")
# Of an item, and in the totals.
VAT = Label("VAT", "VAT")
ITEM_TOTAL = Label("total of an item", "Total")
COLUMNS = (PRODUCT, QUANTITY, PRICE, VAT, ITEM_TOTAL)
TOTAL_WITHOUT_VAT = Label("total excluding VAT", "Total excl. VAT")
TOTAL_WITH_VAT = Label("total including VAT", "Total incl. VAT")
LABELS = (
    INVOICE,
    CREDIT_INVOICE,
    SHIP_TO,
    TAX_NUMBER,
    *DETAILS,
    *COLUMNS,
    TOTAL_WITHOUT_VAT,
    TOTAL_WITH_VAT,
)
# Words such as "Product" can be in any text, but nobody writes these into a name or an address.
CLEAR_LABELS = (*DETAILS, SHIP_TO, TOTAL_WITHOUT_VAT, TOTAL_WITH_VAT)
