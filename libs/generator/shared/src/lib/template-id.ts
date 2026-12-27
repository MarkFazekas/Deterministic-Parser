/** Names one template version, such as `invoice` / `wise-web` / `0001`. */
export interface TemplateId {
  readonly documentType: string;
  readonly name: string;
  readonly version: string;
}

/** Writes a template version the way documents and the CLI name it, such as `invoice/wise-web/0001`. */
export function formatTemplateId({ documentType, name, version }: TemplateId): string {
  return `${documentType}/${name}/${version}`;
}
