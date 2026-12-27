import { stripVTControlCharacters } from 'node:util';

import { describeInput, type Failure } from '@generator/core';
import { formatTemplateId, type TemplateId } from '@generator/shared';

import { CliError, type ExitCode, exitCodes } from './cli-error';
import { fillText } from './document';
import { formatProblemsAsJson, formatProblemsAsText } from './format-problems';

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

const failureExitCodes = {
  'invalid-input': exitCodes.invalidInput,
  'unknown-template': exitCodes.unknownTemplate,
} as const satisfies Record<Failure['reason'], ExitCode>;

const usage = `Usage: npm run -s cli -- <command>

Commands:
  list                   List the available templates, one per line
  schema <template>      Print the input schema of a template as JSON Schema
  validate <file>        Check a JSON file and print every problem, one per line
  validate <file> --json Print the problems as JSON to the standard output
  fill <file>            Fill the template named in a JSON file and print the HTML document
  render <file> <pdf>    Fill the template named in a JSON file and write the PDF
  help                   Show this help`;

type Command = (args: readonly string[], context: CliContext) => ExitCode | Promise<ExitCode>;

const commands: ReadonlyMap<string, Command> = new Map<string, Command>([
  ['list', listTemplates],
  ['schema', printInputSchema],
  ['validate', validateFile],
  ['fill', fillFile],
  ['render', renderFile],
  ['help', showHelp],
  ['--help', showHelp],
]);

/** Runs one command and returns the exit code of the process. */
export async function runCli(args: readonly string[], context: CliContext): Promise<ExitCode> {
  try {
    return await runCommand(args, context);
  } catch (error) {
    if (!(error instanceof CliError)) {
      throw error;
    }
    context.writeError(`${error.message}\n`);
    return error.exitCode;
  }
}

async function runCommand([name, ...args]: readonly string[], context: CliContext): Promise<ExitCode> {
  if (name === undefined) {
    throw usageError('Missing command.');
  }
  const command = commands.get(name);
  if (command === undefined) {
    throw usageError(`Unknown command: ${name}`);
  }
  return command(args, context);
}

function showHelp(args: readonly string[], { writeOutput }: CliContext): ExitCode {
  takeArguments(args, []);
  writeOutput(`${usage}\n`);
  return exitCodes.success;
}

function listTemplates(args: readonly string[], { templates, writeOutput }: CliContext): ExitCode {
  takeArguments(args, []);
  for (const template of templates) {
    writeOutput(`${formatTemplateId(template)}\n`);
  }
  return exitCodes.success;
}

function printInputSchema(args: readonly string[], context: CliContext): ExitCode {
  const [template] = takeArguments(args, ['template']);
  const outcome = describeInput(template);
  if (!outcome.ok) {
    return reportFailure(outcome, context);
  }
  context.writeOutput(`${JSON.stringify(outcome.jsonSchema, undefined, 2)}\n`);
  return exitCodes.success;
}

function validateFile(args: readonly string[], context: CliContext): ExitCode {
  const names = args.filter((argument) => argument !== '--json');
  const [file] = takeArguments(names, ['file']);
  const outcome = fillText(readText(file, context));
  if (names.length === args.length) {
    return outcome.ok ? exitCodes.success : reportFailure(outcome, context);
  }
  context.writeOutput(formatProblemsAsJson(outcome.ok ? [] : outcome.problems));
  return outcome.ok ? exitCodes.success : failureExitCodes[outcome.reason];
}

function fillFile(args: readonly string[], context: CliContext): ExitCode {
  const [file] = takeArguments(args, ['file']);
  const outcome = fillText(readText(file, context));
  if (!outcome.ok) {
    return reportFailure(outcome, context);
  }
  context.writeOutput(outcome.html);
  return exitCodes.success;
}

async function renderFile(args: readonly string[], context: CliContext): Promise<ExitCode> {
  const [file, pdfFile] = takeArguments(args, ['file', 'PDF file']);
  // Two swapped or equal names would otherwise overwrite the input.
  if (!/\.pdf$/i.test(pdfFile)) {
    throw usageError(`The name of the PDF file must end with .pdf: ${pdfFile}`);
  }
  const outcome = fillText(readText(file, context), { bundledFontsOnly: true });
  if (!outcome.ok) {
    return reportFailure(outcome, context);
  }
  const pdf = await makePdf(outcome.html, context);
  try {
    context.writeFile(pdfFile, pdf);
  } catch (error) {
    throw new CliError(exitCodes.usageError, `Cannot write the file: ${String(error)}`);
  }
  return exitCodes.success;
}

function reportFailure({ reason, problems }: Failure, { writeError }: CliContext): ExitCode {
  writeError(formatProblemsAsText(problems));
  return failureExitCodes[reason];
}

async function makePdf(html: string, { renderPdf }: CliContext): Promise<Uint8Array> {
  try {
    return await renderPdf(html);
  } catch (error) {
    // Playwright colours its messages.
    throw new CliError(exitCodes.renderingFailure, `Cannot make the PDF: ${stripVTControlCharacters(String(error))}`);
  }
}

function readText(file: string, { readFile }: CliContext): string {
  try {
    return readFile(file);
  } catch (error) {
    throw new CliError(exitCodes.usageError, `Cannot read the file: ${String(error)}`);
  }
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
