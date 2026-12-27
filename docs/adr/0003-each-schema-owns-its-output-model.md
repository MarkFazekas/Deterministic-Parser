# Each schema owns its output model

A consumer of thousands of schemas would like one common invoice model. We do not start with one: each schema has its own Pydantic output model, because layouts differ in fields, tax and wording, and a common model guessed from one or two layouts would be wrong. The models are not unrelated either. Each one inherits from the model of its document type, such as `Invoice`, and more specific shared models can stand in between, such as `Invoice` → `HuInvoice` → the model of one layout, such as that of the tax authority's online invoicing tool.

## Consequences

- A field moves up to a shared model only when several schemas prove that it means the same in all of them. `Invoice` starts with invoice number, issue date, due date, currency and total, and each of them may be empty.
- A consumer can rely on the shared fields for every invoice, and needs to know the schema for the rest.
- Results of two schemas cannot be compared reliably. A file that more than one schema parses completely is therefore an error, not a choice by order.
- The generator's templates share no model at all ([ADR 0002](0002-each-template-owns-its-whole-stack.md)). The difference is deliberate: a template's input is filled in for that one template, while the parser's output is read by programs that handle many layouts.
