# Each template owns its whole stack

There is no common invoice model in the generator. Each template owns its input schema (Zod), its calculation (TypeScript), its HTML + CSS and its full Angular UI page, because fields, language, tax and invoice kind differ from template to template, and a later terms and conditions template needs something else entirely, such as a Markdown editor. A common model would grow with every template and cost more work than the repetition it saves.

## Consequences

- The shared UI is only the shell: template picker, JSON save and load, PDF button. Other code becomes common only where the repetition is real.
- The input schema, calculation and HTML do not depend on Angular, because the CLI uses them too. The HTML contains no JavaScript; it receives finished values.
- The rule is about templates. Versions of one template may share code in a `common` folder of that template, which no other template can import.
