/** The folder of the template version that a file belongs to, such as `libs/generator/templates/invoice/acme/0001/`. */
export function templateFolderOf(file: string): string | undefined {
  return /^libs\/generator\/templates\/[^/]+\/[^/]+\/\d{4}\//.exec(file)?.[0];
}
