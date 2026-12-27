import { stripVTControlCharacters } from 'node:util';

import { formatTemplateId, type TemplateId } from '@generator/shared';

import { CliError, type ExitCode, exitCodes } from './cli-error';
import { fillTemplate, parseDocument } from './document';

/** What the CLI needs from its surroundings, so that it can run inside a test. */
export interface CliContext {
  readonly templates: readonly TemplateId[];
  /** Returns the text of a file, or throws an error that says why it cannot be read. */
  readonly readFile: (file: string) => string;
  /** Writes a file, or throws an error that says why it cannot be written. */
  readonly writeFile: (file: string, bytes: Uint8Array) => void;
  /** Turns an HTML document into a PDF, or fails with an error that says why. */
  readonly renderPdf: (html: string) => Promise<Uint8Array>;
  readonly writeOutput: (text: string) => void;
  readonly writeError: (text: string) => void;
}

const usage = `Usage: npm run -s cli -- <command>

Commands:
  list                   List the available templates, one per line
  fill <file>            Fill the template named in a JSON file and print the HTML document
  render <file> <pdf>    Fill the template named in a JSON file and write the PDF
  help                   Show this help`;

/** Runs one command and returns the exit code of the process. */
export async function runCli(args: readonly string[], context: CliContext): Promise<ExitCode> {
  try {
    await runCommand(args, context);
  } catch (error) {
    if (!(error instanceof CliError)) {
      throw error;
    }
    context.writeError(`${error.message}\n`);
    return error.exitCode;
  }
  return exitCodes.success;
}

async function runCommand([command, ...rest]: readonly string[], context: CliContext): Promise<void> {
  switch (command) {
    case undefined: {
      throw usageError('Missing command.');
    }
    case 'list': {
      takeArguments(rest, []);
      listTemplates(context);
      return;
    }
    case 'fill': {
      const [file] = takeArguments(rest, ['file']);
      context.writeOutput(fillTemplate(readDocument(file, context)));
      return;
    }
    case 'render': {
      const [file, pdfFile] = takeArguments(rest, ['file', 'PDF file']);
      await renderFile(file, pdfFile, context);
      return;
    }
    case 'help':
    case '--help': {
      takeArguments(rest, []);
      context.writeOutput(`${usage}\n`);
      return;
    }
    default: {
      throw usageError(`Unknown command: ${command}`);
    }
  }
}

function listTemplates({ templates, writeOutput }: CliContext): void {
  for (const template of templates) {
    writeOutput(`${formatTemplateId(template)}\n`);
  }
}

async function renderFile(file: string, pdfFile: string, context: CliContext): Promise<void> {
  // Two swapped or equal names would otherwise overwrite the input.
  if (!/\.pdf$/i.test(pdfFile)) {
    throw usageError(`The name of the PDF file must end with .pdf: ${pdfFile}`);
  }
  const html = fillTemplate(readDocument(file, context), { bundledFontsOnly: true });
  const pdf = await makePdf(html, context);
  try {
    context.writeFile(pdfFile, pdf);
  } catch (error) {
    throw new CliError(exitCodes.usageError, `Cannot write the file: ${String(error)}`);
  }
}

async function makePdf(html: string, { renderPdf }: CliContext): Promise<Uint8Array> {
  try {
    return await renderPdf(html);
  } catch (error) {
    // Playwright colours its messages.
    throw new CliError(exitCodes.renderingFailure, `Cannot make the PDF: ${stripVTControlCharacters(String(error))}`);
  }
}

function readDocument(file: string, { readFile }: CliContext): unknown {
  let text: string;
  try {
    text = readFile(file);
  } catch (error) {
    throw new CliError(exitCodes.usageError, `Cannot read the file: ${String(error)}`);
  }
  return parseDocument(text);
}

/** Returns exactly the named arguments; a missing or an extra one is a usage error. */
function takeArguments<const Names extends readonly string[]>(
  args: readonly string[],
  names: Names,
): { [Index in keyof Names]: string } {
  const missing = names[args.length];
  if (missing !== undefined) {
    throw usageError(`Missing ${missing}.`);
  }
  if (args.length > names.length) {
    throw usageError(`Unexpected argument: ${args.slice(names.length).join(' ')}`);
  }
  return args as { [Index in keyof Names]: string };
}

function usageError(message: string): CliError {
  return new CliError(exitCodes.usageError, `${message}\n\n${usage}`);
}
