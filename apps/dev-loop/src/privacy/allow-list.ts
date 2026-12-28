import { templateFolderOf, templatesFolder } from '../template-folder.ts';

const commonList = 'apps/dev-loop/allowed.txt';

/** A list of texts that may be public: the common one, or that of one template version, which stands beside it. */
export interface AllowList {
  readonly file: string;
  readonly lines: readonly string[];
}

/** A file with the names of the schemas that it belongs to, such as `invoice/acme`. */
export interface Owned {
  readonly file: string;
  readonly schemas?: readonly string[];
}

/** Whether a file of the repository is a list. */
export function isAllowList(file: string): boolean {
  const folder = templateFolderOf(file);
  return file === commonList || (folder !== undefined && file === `${folder}allowed.txt`);
}

/**
 * The allowed texts that count for a file. The list of a template counts for its own files and for those of the schemas
 * with its name, because they describe the same layout, but not for those of another template or schema. A file outside
 * of all of them, such as a message, a registration or shared code, may name what any template may.
 */
export function linesFor({ file, schemas = [] }: Owned, lists: readonly AllowList[]): string[] {
  const template = templateFolderOf(file);
  const counting = lists.filter((list) => {
    const owner = templateFolderOf(list.file);
    if (owner === undefined) {
      return true;
    }
    return template === undefined
      ? schemas.length === 0 || schemas.some((name) => owner.startsWith(`${templatesFolder}/${name}/`))
      : owner === template;
  });
  return counting.flatMap(({ lines }) => lines);
}
