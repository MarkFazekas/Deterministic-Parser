/** Where a command works. */
export interface Context {
  /** Root of the repository. */
  readonly workspace: string;
  /** Holds everything that shows a part of an original; never in git. */
  readonly privateFolder: string;
  /**
   * The commit up to which everything is public. The push hook asks the remote for it, because the own note of
   * `origin/main` can be wrong. Missing when a person runs a command.
   */
  readonly publicCommit?: string | undefined;
  readonly print: (text: string) => void;
}

/** Returns whether the command found nothing wrong. */
export type Command = (args: readonly string[], context: Context) => Promise<boolean>;
