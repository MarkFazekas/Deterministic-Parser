import { fillDocument, type Problem } from '@generator/core';
import { formatTemplateId, type TemplateId } from '@generator/shared';

/** What the CLI needs from its surroundings, so that it can run inside a test. */
export interface CliContext {
  readonly templates: readonly TemplateId[];
  /** Returns the text of a file, or throws an error that says why it cannot be read. */
  readonly readFile: (file: string) => string;
  readonly writeOutput: (text: string) => void;
  readonly writeError: (text: string) => void;
}

/** Exit codes of the CLI; scripts rely on them, so an existing code never changes its meaning. */
export const exitCodes = { success: 0, usageError: 2, invalidInput: 3 } as const;

/** One of {@link exitCodes}. */
export type ExitCode = (typeof exitCodes)[keyof typeof exitCodes];

const usage = `Usage: npm run -s cli -- <command>

Commands:
  list           List the available templates, one per line
  fill <file>    Fill the template named in a JSON file and print the HTML document
  help           Show this help
`;

/** Runs one command and returns the exit code of the process. */
export function runCli(args: readonly string[], context: CliContext): ExitCode {
  const [command, ...rest] = args;
  switch (command) {
    case undefined: {
      return reportUsageError('Missing command.', context);
    }
    case 'list': {
      return rest.length > 0 ? reportUnexpected(rest, context) : listCommand(context);
    }
    case 'fill': {
      return fillCommand(rest, context);
    }
    case 'help':
    case '--help': {
      return rest.length > 0 ? reportUnexpected(rest, context) : helpCommand(context);
    }
    default: {
      return reportUsageError(`Unknown command: ${command}`, context);
    }
  }
}

function listCommand({ templates, writeOutput }: CliContext): ExitCode {
  for (const template of templates) {
    writeOutput(`${formatTemplateId(template)}\n`);
  }
  return exitCodes.success;
}

function helpCommand({ writeOutput }: CliContext): ExitCode {
  writeOutput(usage);
  return exitCodes.success;
}

function fillCommand([file, ...rest]: readonly string[], context: CliContext): ExitCode {
  if (file === undefined) {
    return reportUsageError('Missing file.', context);
  }
  if (rest.length > 0) {
    return reportUnexpected(rest, context);
  }
  let text: string;
  try {
    text = context.readFile(file);
  } catch (error) {
    context.writeError(`Cannot read the file: ${String(error)}\n`);
    return exitCodes.usageError;
  }
  let document: unknown;
  try {
    document = JSON.parse(text);
  } catch (error) {
    context.writeError(`Not a JSON file: ${String(error)}\n`);
    return exitCodes.invalidInput;
  }
  return fillAndPrint(document, context);
}

function fillAndPrint(document: unknown, { writeOutput, writeError }: CliContext): ExitCode {
  const outcome = fillDocument(document);
  if (!outcome.ok) {
    writeError(outcome.problems.map((problem) => `${formatProblem(problem)}\n`).join(''));
    return exitCodes.invalidInput;
  }
  writeOutput(outcome.html);
  return exitCodes.success;
}

/** Writes a problem as `items[0].unitCost: message`. */
function formatProblem({ path, message }: Problem): string {
  const field = path.map((key) => (typeof key === 'number' ? `[${String(key)}]` : `.${formatKey(String(key))}`));
  return `${field.join('').replace(/^\./, '') || 'document'}: ${message}`;
}

/** Quotes an unusual key, so that a hostile file cannot send control characters to the terminal. */
function formatKey(key: string): string {
  return /^\w+$/.test(key) ? key : JSON.stringify(key);
}

function reportUnexpected(args: readonly string[], context: CliContext): ExitCode {
  return reportUsageError(`Unexpected argument: ${args.join(' ')}`, context);
}

function reportUsageError(message: string, { writeError }: CliContext): ExitCode {
  writeError(`${message}\n\n${usage}`);
  return exitCodes.usageError;
}
