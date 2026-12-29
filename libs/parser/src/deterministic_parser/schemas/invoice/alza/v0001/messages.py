"""The sentences of the layout that have no label. Any other wording can say that the document is worth something else.

They are no labels of the schema, because they do not tell what stands beside them. Only the sentence about the payment
has wordings in the `.po` files: it says that the document is paid. The others are texts of the shop, so they stay
unknown and cause a warning.
"""

from deterministic_parser.schema import Label
from deterministic_parser.schemas.invoice.alza.v0001.labels import LANGUAGES

PAYMENT_NOTE = LANGUAGES.label("sentence about the payment", "First of two parts.", "Second of three parts.")
NOTE = Label(
    "note",
    "The hook is in the bag with the seeds.",
    "Every plank has a grain of its own, so no two of them look the same.",
)
OFFERS_TITLE = Label("title of the offers", "Services that you forgot to buy")
OFFERS_NOTE = Label("note below the offers", "Ladders stay in the workshop, so bring your own.")
TERMS = Label("terms")
