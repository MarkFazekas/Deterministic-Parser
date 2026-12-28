import type { components, operations } from './service-api';

/** The answer of the parser, with any status. */
export type ParseResult = operations['parse']['responses'][200]['content']['application/json'];

/** The name of a schema and its version. */
export type SchemaVersion = components['schemas']['SchemaVersion'];

/** Fields of an answer that nobody has checked yet. */
type Fields = Readonly<Record<string, unknown>>;

/** What each status means. A new status does not compile until it is described here. */
const meanings: Readonly<Record<ParseResult['status'], { readonly title: string; readonly explanation: string }>> = {
  complete: { title: 'Success', explanation: 'The schema accounts for every visible character of the PDF.' },
  incomplete: {
    title: 'Incomplete',
    explanation:
      'No schema accounts for every visible character. This is the best match, and its data is not complete.',
  },
  ambiguous: {
    title: 'Ambiguous',
    explanation: 'Several schemas read the whole PDF, so none of them is chosen.',
  },
  unknown_layout: { title: 'Unknown layout', explanation: 'No schema recognises this PDF.' },
  no_readable_text: {
    title: 'No readable text',
    explanation: 'The PDF is probably a scan. Text recognition (OCR) may help.',
  },
  unreadable_file: { title: 'Unreadable file', explanation: 'The file cannot be read.' },
};

/** Whether the part that the page shows of a result with this status is there. */
const checks: Readonly<Record<ParseResult['status'], (answer: Fields) => boolean>> = {
  complete: hasSchemaVersion,
  incomplete: hasSchemaVersion,
  ambiguous: ({ matches }) =>
    Array.isArray(matches) && matches.every((match: Fields | null) => hasSchemaVersion(match ?? {})),
  unknown_layout: () => true,
  no_readable_text: () => true,
  unreadable_file: ({ message }) => typeof message === 'string',
};

/** Whether an answer is a result with a status that this page knows, and with everything that the page shows of it. */
export function isParseResult(answer: unknown): answer is ParseResult {
  const fields = (answer ?? {}) as Fields;
  const { status } = fields;
  return typeof status === 'string' && Object.hasOwn(checks, status) && checks[status as ParseResult['status']](fields);
}

function hasSchemaVersion({ schema_version: schema }: Fields): boolean {
  const { document_type: type, name, version } = (schema ?? {}) as Fields;
  return [type, name, version].every((part) => typeof part === 'string');
}

/** Says what a result means, without any of its data. */
export function describeResult(answer: ParseResult): {
  readonly title: string;
  readonly explanation: string;
  readonly schemas: readonly SchemaVersion[];
} {
  const { title, explanation } = meanings[answer.status];
  return {
    title,
    explanation: answer.status === 'unreadable_file' ? answer.message : explanation,
    schemas: listSchemas(answer),
  };
}

function listSchemas(answer: ParseResult): readonly SchemaVersion[] {
  if (answer.status === 'ambiguous') {
    return answer.matches.map((match) => match.schema_version);
  }
  return answer.status === 'complete' || answer.status === 'incomplete' ? [answer.schema_version] : [];
}
