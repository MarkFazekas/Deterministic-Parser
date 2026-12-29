"""Knows the forms of the numbers of the seller and the buyer, so that no other text is taken for one."""

from deterministic_parser.schemas.invoice.billingo.codes import TAX_NUMBER

EU_TAX_NUMBER = "[A-Z]{2}[0-9]{8,12}"
# A buyer can have either, without a word that says which one it is.
BUYER_TAX_NUMBER = f"{TAX_NUMBER}|{EU_TAX_NUMBER}"
# At least seven digits and no space. A postal code has fewer, and a street has a space.
LONG_NUMBER = r"(?=(?:[^0-9]*[0-9]){7})\S+"
# That of a company, or that of a person with a business.
REGISTRATION_NUMBER = "[0-9]{2}-[0-9]{2}-[0-9]{6}|[0-9]{8}"
IBAN = "[A-Z]{2}[0-9]{2}[0-9A-Z]{10,}"
