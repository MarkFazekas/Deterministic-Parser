/** Exit codes of the CLI; scripts rely on them, so an existing code never changes its meaning. */
export const exitCodes = {
  success: 0,
  usageError: 2,
  invalidInput: 3,
  renderingFailure: 4,
  unknownTemplate: 5,
} as const;

/** One of {@link exitCodes}. */
export type ExitCode = (typeof exitCodes)[keyof typeof exitCodes];

/** Ends a command with a message for the user. */
export class CliError extends Error {
  readonly exitCode: ExitCode;

  /** Takes the exit code of the process and the message to print. */
  constructor(exitCode: ExitCode, message: string) {
    super(message);
    this.exitCode = exitCode;
  }
}
