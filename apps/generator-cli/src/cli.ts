import { stripVTControlCharacters } from 'node:util';

import { describeInput, type Failure } from '@generator/core';
import { formatTemplateId } from '@generator/shared';

import { CliError, type ExitCode, exitCodes } from './cli-error';
import type { CliContext } from './context';
import { fillFile } from './document';
import { formatProblemsAsJson, formatProblemsAsText } from './format-problems';
import { parseServerOptions, runServer } from './serve';
import { usage, usageError } from './usage';

const failureExitCodes = {
  'invalid-input': exitCodes.invalidInput,
  'unknown-template': exitCodes.unknownTemplate,
} as const satisfies Record<Failure['reason'], ExitCode>;

type Command = (args: readonly string[], context: CliContext) => ExitCode | Promise<ExitCode>;

const commands: ReadonlyMap<string, Command> = new Map<string, Command>([
  ['list', listTemplates],
  ['schema', printInputSchema],
  ['validate', validateFile],
  ['fill', printHtml],
  ['render', renderFile],
  ['serve', serve],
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
  const outcome = fillFile(readBytes(file, context));
  if (names.length === args.length) {
    return outcome.ok ? exitCodes.success : reportFailure(outcome, context);
  }
  context.writeOutput(formatProblemsAsJson(outcome.ok ? [] : outcome.problems));
  return outcome.ok ? exitCodes.success : failureExitCodes[outcome.reason];
}

function printHtml(args: readonly string[], context: CliContext): ExitCode {
  const [file] = takeArguments(args, ['file']);
  const outcome = fillFile(readBytes(file, context));
  if (!outcome.ok) {
    return reportFailure(outcome, context);
  }
  context.writeOutput(outcome.html);
  return exitCodes.success;
}

async function renderFile(args: readonly string[], context: CliContext): Promise<ExitCode> {
  const names = args.filter((argument) => argument !== '--original-fonts');
  const [file, pdfFile] = takeArguments(names, ['file', 'PDF file']);
  // Two swapped or equal names would otherwise overwrite the input.
  if (!/\.pdf$/i.test(pdfFile)) {
    throw usageError(`The name of the PDF file must end with .pdf: ${pdfFile}`);
  }
  const fontSource = names.length === args.length ? 'bundled' : 'original';
  const outcome = fillFile(readBytes(file, context), { fontSource });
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

async function serve(args: readonly string[], context: CliContext): Promise<ExitCode> {
  const options = parseServerOptions(args);
  // A missing browser should show now and not when the user has filled in a form.
  await makePdf('<p>Test</p>', context);
  await runServer(options, context);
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

function readBytes(file: string, { readFile }: CliContext): Uint8Array {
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
