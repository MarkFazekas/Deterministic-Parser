/** The keys and list positions, counted from 0, that lead to a field. */
export type FieldPath = readonly PropertyKey[];

/** One reason why a value of an input document is not valid. */
export interface FieldProblem {
  readonly path: FieldPath;
  readonly message: string;
}

/** What the UI shell needs from the page of a template. The shell also calls the methods while it renders. */
export interface TemplatePage {
  /**
   * The fields whose values need correction, in the order of the form. The input document counts only when there are
   * none. An empty field is among them only if the template requires it.
   */
  listErrors(): readonly FieldPath[];
  /** Moves the focus to the first value that needs correction. */
  focusFirstError(): void;
  /** The input document as filled in. */
  toDocument(): unknown;
  /**
   * Fills in every field from an input document that the template accepts. The shell calls it at most once, on a new
   * page that the user has not seen yet.
   */
  loadDocument(document: unknown): void;
}

/**
 * The names of the fields as the form shows them, by path: `terms`, `settings.rounding`, `items` for a list, `items[]`
 * for one of its entries and `items[].quantity` for a field of the entry.
 */
export type FieldLabels = Readonly<Record<string, string>>;
