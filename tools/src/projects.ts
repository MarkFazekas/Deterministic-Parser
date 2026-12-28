import { globSync, readFileSync } from 'node:fs';
import path from 'node:path';

/** The types a project can have, each with the types it may import. */
const allowedImports = {
  shared: ['shared'],
  // Only what the versions of its own template share; see `boundaryConstraints`.
  model: ['shared', 'model'],
  core: ['shared', 'model'],
  renderer: [],
  form: ['shared'],
  page: ['shared', 'model', 'form', 'page'],
  cli: ['shared', 'core', 'renderer'],
  app: ['shared', 'core', 'page'],
  site: [],
  e2e: ['shared', 'core'],
  // The parser shares no code with the generator (ADR 0001).
  'parser-app': [],
  'parser-e2e': [],
  tool: [],
  python: [],
} as const satisfies Record<string, readonly string[]>;

/** What a project is, from its `type:` tag. */
export type ProjectType = keyof typeof allowedImports;

/** One Nx project, as far as the lint rules need to know it. */
export interface Project {
  /** Folder of the project, relative to the workspace, with forward slashes. */
  readonly root: string;
  readonly type: ProjectType;
  /** The `template:` tag, on template models and pages only. Without a version, its versions share the project. */
  readonly template?: string;
}

/** One entry of the `depConstraints` of `@nx/enforce-module-boundaries`. */
export interface BoundaryConstraint {
  readonly sourceTag: string;
  readonly onlyDependOnLibsWithTags: string[];
  readonly bannedExternalImports?: string[];
}

const projectTypes = Object.keys(allowedImports) as ProjectType[];
const frameworkFree: ReadonlySet<ProjectType> = new Set(['shared', 'model', 'core', 'renderer', 'cli']);
const templateParts: ReadonlySet<ProjectType> = new Set(['model', 'page']);
const templateTag = /^template:[a-z\d-]+\/[a-z\d-]+(?:\/\d{4})?$/;

/** Reads every project of the workspace and fails on missing or wrong tags, which would switch rules off silently. */
export function readProjects(workspaceRoot: string): Project[] {
  return globSync('**/project.json', {
    cwd: workspaceRoot,
    exclude: (entry) => /^(?:\..+|node_modules|dist)$/.test(path.basename(entry)),
  })
    .toSorted((left, right) => left.localeCompare(right))
    .map((file) => {
      const { tags = [] } = JSON.parse(readFileSync(path.join(workspaceRoot, file), 'utf8')) as { tags?: string[] };
      return parseProject(path.dirname(file).replaceAll('\\', '/'), tags);
    });
}

/** Turns the tags of one project into its type and template. */
export function parseProject(root: string, tags: readonly string[]): Project {
  const [type, ...otherTypes] = projectTypes.filter((name) => tags.includes(`type:${name}`));
  const [template, ...otherTags] = tags.filter((tag) => tag !== `type:${type ?? ''}`);
  if (type === undefined || otherTypes.length > 0) {
    throw new Error(`${root}: needs exactly one tag type:<${projectTypes.join('|')}>`);
  }
  const isTemplateValid = templateParts.has(type) ? templateTag.test(template ?? '') : template === undefined;
  if (!isTemplateValid || otherTags.length > 0) {
    throw new Error(`${root}: a model or page needs one tag like template:invoice/wise-web/0001, others need none`);
  }
  return template === undefined ? { root, type } : { root, type, template };
}

/** Who may import whom: by type, and inside one template version with what the versions of its template share. */
export function boundaryConstraints(projects: readonly Project[]): BoundaryConstraint[] {
  const templates = new Set(projects.flatMap(({ template }) => template ?? []));
  return [
    ...projectTypes.map((type) => ({
      sourceTag: `type:${type}`,
      onlyDependOnLibsWithTags: allowedImports[type].map((target) => `type:${target}`),
      ...(frameworkFree.has(type) && { bannedExternalImports: ['@angular/*', 'rxjs', 'rxjs/*'] }),
    })),
    ...Array.from(templates, (template) => ({
      sourceTag: template,
      onlyDependOnLibsWithTags: [...new Set([template, template.replace(/\/\d{4}$/, '')]), 'type:shared', 'type:form'],
    })),
  ];
}

/** Glob patterns for the files with one of the extensions in all projects of the given types. */
export function filesOf(projects: readonly Project[], types: readonly ProjectType[], extensions: string): string[] {
  return projects.filter(({ type }) => types.includes(type)).map(({ root }) => `${root}/**/*.${extensions}`);
}
