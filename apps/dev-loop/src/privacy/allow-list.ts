import { templateFolderOf } from '../template-folder.ts';

const commonList = 'apps/dev-loop/allowed.txt';

/** A list of texts that may be public: the common one, or that of one template version, which stands beside it. */
export interface AllowList {
  readonly file: string;
  readonly lines: readonly string[];
}

/** Whether a file of the repository is a list. */
export function isAllowList(file: string): boolean {
  const folder = templateFolderOf(file);
  return file === commonList || (folder !== undefined && file === `${folder}allowed.txt`);
}

/**
 * The allowed texts that count for a file. The list of a template does not count for the files of another one. A file
 * outside of all templates, such as a message or a registration, may name what any template may.
 */
export function linesFor(file: string, lists: readonly AllowList[]): string[] {
  const template = templateFolderOf(file);
  const counting = lists.filter((list) => {
    const owner = templateFolderOf(list.file);
    return template === undefined || owner === undefined || owner === template;
  });
  return counting.flatMap(({ lines }) => lines);
}
