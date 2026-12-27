import type { TemplateId } from '@generator/core';

/** What the CLI needs from its surroundings, so that it can run inside a test. */
export interface CliContext {
  readonly templates: readonly TemplateId[];
  readonly writeOutput: (text: string) => void;
  readonly writeError: (text: string) => void;
}

/** Exit codes of the CLI; scripts rely on them, so an existing code never changes its meaning. */
export const exitCodes = { success: 0, usageError: 2 } as const;

/** One of {@link exitCodes}. */
export type ExitCode = (typeof exitCodes)[keyof typeof exitCodes];

const usage = `Usage: npm run -s cli -- <command>

Commands:
  list    List the available templates, one per line
  help    Show this help
`;

/** Runs one command and returns the exit code of the process. */
export function runCli(args: readonly string[], context: CliContext): ExitCode {
  const [command, ...rest] = args;
  if (command === undefined) {
    return reportUsageError('Missing command.', context);
  }
  if (rest.length > 0) {
    return reportUsageError(`Unexpected argument: ${rest.join(' ')}`, context);
  }
  switch (command) {
    case 'list': {
      return listCommand(context);
    }
    case 'help':
    case '--help': {
      context.writeOutput(usage);
      return exitCodes.success;
    }
    default: {
      return reportUsageError(`Unknown command: ${command}`, context);
    }
  }
}

function listCommand({ templates, writeOutput, writeError }: CliContext): ExitCode {
  if (templates.length === 0) {
    // Not on the standard output, where a script would take it for a template.
    writeError('No templates available.\n');
  }
  for (const { documentType, name, version } of templates) {
    writeOutput(`${documentType}/${name}/${version}\n`);
  }
  return exitCodes.success;
}

function reportUsageError(message: string, { writeError }: CliContext): ExitCode {
  writeError(`${message}\n\n${usage}`);
  return exitCodes.usageError;
}
