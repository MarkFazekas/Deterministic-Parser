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

/** Text fields that refuse hostile text for a reason that the schema cannot say. */
const otherFields: ReadonlySet<string> = new Set([
  // Must be the name of the template.
  'template',
  // Must be a part of `helpNote`, which gets hostile text.
  'helpLink',
]);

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
    if (otherFields.has(field) || !takesFreeText(fieldSchema)) {
      return text;
    }
    const { maxLength = Infinity } = fieldSchema;
    const fitting = hostileTexts.map((make) => make(texts.size)).find(({ length }) => length <= maxLength);
    if (fitting === undefined) {
      throw new Error(`No hostile text is short enough for ${field}`);
    }
    texts.set(field, fitting);
    // After the old text if possible, because another field may have to be a part of it.
    const both = `${text} ${fitting}`;
    return both.length <= maxLength ? both : fitting;
  });
  return { document, texts };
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

/** Whether a field is no choice, and has no pattern that hostile text cannot match, such as that of a date. */
function takesFreeText({ enum: choices, pattern, allOf = [] }: FieldSchema): boolean {
  const matches = pattern === undefined || hostileTexts.some((make) => new RegExp(pattern).test(make(0)));
  return choices === undefined && matches && allOf.every((part) => takesFreeText(part));
}

/** Changes each text of a document. Of a list, the first entry stands for all. */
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
    return value.slice(0, 1).map((entry) => mapTexts(entry, schema?.items, change, [...path, '0']));
  }
  return Object.fromEntries(
    Object.entries(value).map(([key, entry]) => [
      key,
      mapTexts(entry, schema?.properties?.[key], change, [...path, key]),
    ]),
  );
}
