"""All designs of Invoice / billingo, for the tests of what they share."""

from typing import Any

import billingo
import billingo_blue
import billingo_grey
import pytest
from billingo_designs import Reader

type Design = Reader[Any]

# No buyer has a tax number. That of the blue design is the last line of the address, and the others have a label.
BLUE_ADDRESS = billingo_blue.PLAIN.buyer_address[:-1]
FIRST = Reader(billingo.vary(buyer=()), billingo.DESIGN.make)
GREY = Reader(billingo_grey.vary(buyer=()), billingo_grey.DESIGN.make)
BLUE = Reader(billingo_blue.vary(buyer_address=BLUE_ADDRESS), billingo_blue.DESIGN.make)
DESIGNS = (FIRST, GREY, BLUE)
EACH_DESIGN = pytest.mark.parametrize("design", DESIGNS, ids=("first", "grey", "blue"))
