/** The names of a new template version in all their forms. */
export interface TemplateName {
  /** Such as `invoice/wise-web/0001`. */
  readonly id: string;
  readonly documentType: string;
  readonly name: string;
  readonly version: string;
  /** Name of the Nx project, such as `invoice-wise-web-0001-model`. */
  readonly project: string;
  /** Name of the exported constant, such as `wiseWeb0001`. */
  readonly constant: string;
  /** For readers, such as `Invoice / Wise Web / 0001`. */
  readonly title: string;
}

/** Reads the name of a template version, and fails when it is not `type/name/0001`. */
export function parseTemplateName(id: string): TemplateName {
  const [, documentType, name, version] = /^([a-z][a-z\d-]*)\/([a-z][a-z\d-]*)\/(\d{4})$/.exec(id) ?? [];
  if (documentType === undefined || name === undefined || version === undefined) {
    throw new Error(`Not the name of a template version, such as invoice/wise-web/0001: ${id}`);
  }
  return {
    id,
    documentType,
    name,
    version,
    project: `${documentType}-${name}-${version}-model`,
    constant: `${name.replaceAll(/-(.)/g, (_, letter: string) => letter.toUpperCase())}${version}`,
    title: [capitalize(documentType), capitalize(name), version].join(' / '),
  };
}

function capitalize(name: string): string {
  return name
    .split('-')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
}
