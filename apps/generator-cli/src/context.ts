import type { TemplateId } from '@generator/shared';

/** What the CLI needs from its surroundings, so that it can run inside a test. */
export interface CliContext {
  readonly templates: readonly TemplateId[];
  /** Returns the bytes of a file, or throws an error that says why it cannot be read. */
  readonly readFile: (file: string) => Uint8Array;
  /** Writes a file, or throws an error that says why it cannot be written. */
  readonly writeFile: (file: string, bytes: Uint8Array) => void;
  /** Turns an HTML document into a PDF, or fails with an error that says why. */
  readonly renderPdf: (html: string) => Promise<Uint8Array>;
  /** Resolves when the user stops a command that runs until then. */
  readonly untilStopped: () => Promise<unknown>;
  readonly writeOutput: (text: string) => void;
  readonly writeError: (text: string) => void;
}
