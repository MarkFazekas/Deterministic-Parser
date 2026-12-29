"""The sentences of the layout that have no label. Any other wording can say that the document is worth something else.

They are no labels of the schema, because they do not tell what stands beside them.
"""

from deterministic_parser.schema import Label

PAYMENT_NOTE = Label("sentence about the payment", "First of two parts.", "Second of three parts.")
NOTE = Label(
    "note",
    "The hook is in the bag with the seeds.",
    "Every plank has a grain of its own, so no two of them look the same.",
)
OFFERS_TITLE = Label("title of the offers", "Services that you forgot to buy")
OFFERS_NOTE = Label("note below the offers", "Ladders stay in the workshop, so bring your own.")
TERMS = Label("terms")
