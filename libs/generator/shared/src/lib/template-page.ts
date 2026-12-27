import type { Template } from './template';

/** What the UI shell needs from the page of a template. The shell also calls the methods while it renders. */
export interface TemplatePage {
  readonly template: Template;
  /** The number of values that need correction. The input document counts only when there are none. */
  countErrors(): number;
  /** Moves the focus to the first value that needs correction. */
  focusFirstError(): void;
  /** The input document as filled in. */
  toDocument(): unknown;
}
