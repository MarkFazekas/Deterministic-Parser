/** Where the templates of the generator are. */
export const templatesFolder = 'libs/generator/templates';

/** The folder of the template version that a file belongs to, such as `libs/generator/templates/invoice/acme/0001/`. */
export function templateFolderOf(file: string): string | undefined {
  return /^libs\/generator\/templates\/[^/]+\/[^/]+\/\d{4}\//.exec(file)?.[0];
}

/**
 * The template versions, such as `invoice/acme/0001`, that own one of the files. A file elsewhere belongs to those whose
 * name is in its path, as in `acme-pages.spec.ts`.
 */
export function listTemplates(files: readonly string[], allFiles: readonly string[]): string[] {
  const owners = new Set(files.flatMap((file) => templateFolderOf(file) ?? []));
  const others = files.filter((file) => templateFolderOf(file) === undefined).map((file) => file.split(/[^a-z\d]+/));
  const known = new Set(allFiles.flatMap((file) => templateFolderOf(file) ?? []));
  for (const folder of known) {
    const name = ` ${nameOf(folder)} `;
    if (others.some((words) => ` ${words.join(' ')} `.includes(name))) {
      owners.add(folder);
    }
  }
  return Array.from(owners, (folder) => folder.split('/').slice(3, 6).join('/')).toSorted((left, right) =>
    left.localeCompare(right),
  );
}

/** The words of `acme-web` in `libs/generator/templates/invoice/acme-web/0001/`. */
function nameOf(folder: string): string {
  return (folder.split('/', 5)[4] ?? '').replaceAll('-', ' ');
}
