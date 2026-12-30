/** What the test reads of the JSON Schema of an input document. */
export interface FieldSchema {
  readonly type?: string;
  readonly properties?: Readonly<Record<string, FieldSchema>>;
  readonly items?: FieldSchema;
  readonly enum?: readonly string[];
  readonly pattern?: string;
  readonly allOf?: readonly FieldSchema[];
  readonly maxLength?: number;
}

/** A document with hostile text in many fields. */
export interface HostileDocument {
  readonly document: unknown;
  /** The path of each field with hostile text, such as `items.0.name`, and the text. No two texts are equal. */
  readonly texts: ReadonlyMap<string, string>;
}

/** What must stay plain text in every field, the longest first. The number tells the fields apart. */
const hostileTexts: readonly ((index: number) => string)[] = [
  (index) => `<script>a("b")</script><img src=x onerror='a()'>{{a}}{% if %}</style>&amp;~${String(index)}~`,
  // For a field with at most 30 characters.
  (index) => `<b a="'">{{a}}&amp;</b>~${String(index)}~`,
];

/**
 * Puts hostile text into every field that takes free text by its schema. All are in one document, because each start of
 * the CLI takes much longer than its work. The CLI must take the document, or a field would go untested unnoticed.
 */
export function makeHostileDocument(original: unknown, schema: FieldSchema): HostileDocument {
  const texts = new Map<string, string>();
  const document = mapTexts(original, schema, (text, field, fieldSchema) => {
    const hostileText = hostileTexts.map((make) => make(texts.size)).find((made) => accepts(fieldSchema, made));
    // A document names its template, which is no text of the document.
    if (field === 'template' || (hostileText === undefined && !takesWords(fieldSchema))) {
      return text;
    }
    if (hostileText === undefined) {
      throw new Error(`The field ${field} takes words, but no hostile text`);
    }
    texts.set(field, hostileText);
    // A template may print the old text in a way of its own, such as a number that stays on one line.
    const both = `${text} ${hostileText}`;
    return accepts(fieldSchema, both) ? both : hostileText;
  }) as Record<string, unknown>;
  // The help text must contain the words that it prints like a link.
  if (typeof document['helpLink'] === 'string') {
    document['helpNote'] = `${String(document['helpNote'])} ${document['helpLink']}`;
  }
  return { document, texts };
}

/**
 * Chooses documents that together have every field of all of them, those with the most texts first. A field of a list
 * counts once.
 */
export function chooseDocuments(documents: readonly unknown[], schema: FieldSchema): unknown[] {
  const listed = documents.map((document) => {
    const fields = new Set<string>();
    mapTexts(document, schema, (text, field) => {
      fields.add(field.replaceAll(/\.\d+/g, '.*'));
      return text;
    });
    return { document, fields };
  });
  const covered = new Set<string>();
  return listed
    .toSorted((left, right) => right.fields.size - left.fields.size)
    .filter(({ fields }) => {
      const countBefore = covered.size;
      for (const field of fields) {
        covered.add(field);
      }
      return covered.size > countBefore;
    })
    .map(({ document }) => document);
}

/** Names the fields whose hostile text is missing, or is anywhere in the HTML not exactly the text that was given. */
export function findChangedFields(html: string, texts: ReadonlyMap<string, string>): string[] {
  const printed = Array.from(texts, ([field, text], index) => ({
    field,
    escapedText: escapeHtml(text),
    mark: `~${String(index)}~`,
  }));
  // Every other place that prints a text leaves its mark.
  let rest = html;
  for (const { escapedText } of printed) {
    rest = rest.replaceAll(escapedText, '');
  }
  return printed
    .filter(({ escapedText, mark }) => !html.includes(escapedText) || rest.includes(mark))
    .map(({ field }) => field);
}

function escapeHtml(text: string): string {
  return text
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&#34;')
    .replaceAll("'", '&#39;');
}

/** Whether a field takes ordinary words, unlike a choice, a number, a date or a barcode. */
function takesWords(schema: FieldSchema): boolean {
  return ['word', 'Two words'].some((text) => accepts(schema, text));
}

function accepts(
  { enum: choices, pattern = '', allOf = [], maxLength = Infinity }: FieldSchema,
  text: string,
): boolean {
  return (
    choices === undefined &&
    text.length <= maxLength &&
    new RegExp(pattern).test(text) &&
    allOf.every((part) => accepts(part, text))
  );
}

/** Changes each text of a document. */
function mapTexts(
  value: unknown,
  schema: FieldSchema | undefined,
  change: (text: string, field: string, schema: FieldSchema) => string,
  path: readonly string[] = [],
): unknown {
  if (typeof value === 'string') {
    if (schema?.type !== 'string') {
      throw new Error(`The schema has no text at ${path.join('.')}`);
    }
    return change(value, path.join('.'), schema);
  }
  if (typeof value !== 'object' || value === null) {
    return value;
  }
  if (Array.isArray(value)) {
    return value.map((entry, index) => mapTexts(entry, schema?.items, change, [...path, String(index)]));
  }
  return Object.fromEntries(
    Object.entries(value).map(([key, entry]) => [
      key,
      mapTexts(entry, schema?.properties?.[key], change, [...path, key]),
    ]),
  );
}
