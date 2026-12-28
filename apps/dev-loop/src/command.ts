/** Where a command works. */
export interface Context {
  /** Root of the repository. */
  readonly workspace: string;
  /** Holds everything that shows a part of an original; never in git. */
  readonly privateFolder: string;
  readonly print: (text: string) => void;
}

/** Returns whether the command found nothing wrong. */
export type Command = (args: readonly string[], context: Context) => Promise<boolean>;
