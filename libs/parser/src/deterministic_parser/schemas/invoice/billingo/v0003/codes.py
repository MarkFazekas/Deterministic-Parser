"""Knows the forms of the numbers of the seller and the buyer, so that no other text is taken for one."""

from deterministic_parser.schemas.invoice.billingo.codes import TAX_NUMBER

# Most countries have only digits behind their two letters. These have other letters too, or fewer digits.
EU_TAX_NUMBER = (
    "[A-Z]{2}[0-9]{8,12}|ATU[0-9]{8}|ES[0-9A-Z][0-9]{7}[0-9A-Z]|FR[0-9A-Z]{2}[0-9]{9}|IE[0-9]{7}[A-Z]{1,2}"
    "|NL[0-9]{9}B[0-9]{2}|RO[0-9]{2,10}|CY[0-9]{8}[A-Z]"
)
# A buyer can have either, without a word that says which one it is.
BUYER_TAX_NUMBER = f"{TAX_NUMBER}|{EU_TAX_NUMBER}"
SEVEN_DIGITS = r"(?:[^0-9{0}]*[0-9]){{7}}"
# At least seven digits, either in one word or on a line without a longer word, such as "EX 9000 0039". A postal code has
# fewer, and beside the number of a building is the name of its street.
LONG_NUMBER = rf"(?:.*\s)?{SEVEN_DIGITS.format(r'\s')}.*|(?!.*[^\W\d_]{{4}}){SEVEN_DIGITS.format('')}.*"
# The number of a country outside the EU can be this short. Nothing else looks like it at the end of an address.
LAST_NUMBER = f"{LONG_NUMBER}|[A-Z]{{2}}[0-9]{{5,}}"
# That of a company, or that of a person with a business.
REGISTRATION_NUMBER = "[0-9]{2}-[0-9]{2}-[0-9]{6}|[0-9]{8}"
# The groups of the account can stand in it.
IBAN = "(?=(?:-?[0-9A-Z]){14})[A-Z]{2}[0-9]{2}(?:-?[0-9A-Z]+)+"
USUAL_SWIFT = "[A-Z]{6}[0-9A-Z]{2}(?:[0-9A-Z]{3})?"
