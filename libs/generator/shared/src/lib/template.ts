import type * as z from 'zod';

import type { TemplateId } from './template-id';

/** A font file that the core inlines, so that a document looks the same on every machine. */
export interface FontFace {
  readonly family: string;
  /**
   * The protected font with the same letter widths that the template names first. A document that does not leave the
   * choice to the browser finds its installed regular style by this full name, and the bold one with ` Bold` added.
   */
  readonly standsInFor?: string;
  readonly weight: 400 | 500 | 600 | 700;
  /** The WOFF2 file in Base64. */
  readonly woff2: string;
}

/** What the body of a template prints. */
export interface Presentation {
  /** Title of the HTML document. */
  readonly title: string;
  /** Finished values for the body; Liquid only places them. */
  readonly values: object;
}

/** One template version: everything the core needs to turn an input document into HTML. */
export interface Template<Input = unknown> {
  readonly id: TemplateId;
  /** Accepts the whole input document, including its `template` name, and rejects unknown fields. */
  readonly inputSchema: z.ZodType<Input>;
  /** Liquid source of everything inside `<body>`. */
  readonly body: string;
  readonly styles: string;
  readonly fonts: readonly FontFace[];
  /** Calculates and formats. A method, not a property, so that templates with different inputs fit in one list. */
  present(input: Input): Presentation;
}
