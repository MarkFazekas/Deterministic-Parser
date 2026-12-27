# The generator and the parser are independent

The generator and the parser describe the same documents, so sharing one invoice model, or generating one side's code from the other, looks natural. We keep them fully separate instead: the generator validates its input with Zod, the parser has its own Pydantic models, and only a human or an AI carries data from one to the other. An error in a shared model would pass on both sides unnoticed, and the parser must also read documents the generator never made.

## Consequences

- No parser test reads generator files. The generator commits sample pairs (`input.json` and PDF); the PDF is copied to the parser's tests, and the expected result is written there in the parser's own structure.
- The copied PDFs and the duplicated field definitions are deliberate.
- Generated PDFs are not enough to test the parser. It also needs PDFs from the real producer, whose internals differ even when the page looks the same.
