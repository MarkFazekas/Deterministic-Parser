/** A document with hostile text in many fields. */
export interface HostileDocument {
  readonly document: unknown;
  /** The path of each field with hostile text, such as `items.0.name`, and the text. No two texts are equal. */
  readonly texts: ReadonlyMap<string, string>;
}

/** Tried one after another until the field takes the result. */
const attempts: readonly ((text: string, hostileText: string) => string)[] = [
  // Another field may have to be a part of the old text.
  (text, hostileText) => text + hostileText,
  // The field may limit the length.
  (_text, hostileText) => hostileText,
  // The field takes only a number, a date or a choice.
  (text) => text,
];

/** What must stay plain text in every field. The number at the end is short, because some fields limit the length. */
function makeHostileText(index: number): string {
  return `<script>alert("1")</script><img src=x onerror='a()'>{{ template }}{% if %}</style>(${String(index)})`;
}

/**
 * Puts hostile text into every field that takes any text. All are in one document, because each start of the CLI takes
 * much longer than its work. `findRefusedFields` returns the paths of the fields that a document has wrong.
 */
export function makeHostileDocument(
  original: unknown,
  findRefusedFields: (document: unknown) => readonly string[],
): HostileDocument {
  const failures = new Map<string, number>();
  for (;;) {
    const texts = new Map<string, string>();
    let count = 0;
    const document = mapTexts(original, (text, field) => {
      count += 1;
      const hostileText = makeHostileText(count);
      const changed = attempts[failures.get(field) ?? 0]?.(text, hostileText) ?? text;
      if (changed !== text) {
        texts.set(field, hostileText);
      }
      return changed;
    });
    const refused = new Set(findRefusedFields(document));
    if (refused.size === 0) {
      return { document, texts };
    }
    if ([...refused].every((field) => !texts.has(field))) {
      throw new Error(`Refused without hostile text: ${[...refused].join(', ')}`);
    }
    for (const field of refused) {
      failures.set(field, (failures.get(field) ?? 0) + 1);
    }
  }
}

/** Changes each text of a document. Of a list, the first entry stands for all. */
function mapTexts(
  value: unknown,
  change: (text: string, field: string) => string,
  path: readonly string[] = [],
): unknown {
  if (typeof value === 'string') {
    return change(value, path.join('.'));
  }
  if (typeof value !== 'object' || value === null) {
    return value;
  }
  if (Array.isArray(value)) {
    return value.slice(0, 1).map((entry) => mapTexts(entry, change, [...path, '0']));
  }
  return Object.fromEntries(
    Object.entries(value).map(([key, entry]) => [key, mapTexts(entry, change, [...path, key])]),
  );
}
