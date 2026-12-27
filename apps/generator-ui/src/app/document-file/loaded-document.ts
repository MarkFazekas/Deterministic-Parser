/** What a navigation brings to the page that it opens. The browser keeps nothing of it, unlike the state of its history. */
export class LoadedDocument {
  /**
   *
   */
  /** Takes a document that its template accepts. */
  constructor(readonly document: unknown) {}
}
