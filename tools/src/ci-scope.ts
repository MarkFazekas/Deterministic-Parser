import path from 'node:path';

/** What a pull request makes the CI check. */
export interface CiScope {
  /** Projects of the job `typescript`. */
  readonly typescript: readonly string[];
  /** Projects of the job `python`. */
  readonly python: readonly string[];
  /** Jobs that nothing in the change can affect. Every other job must succeed. */
  readonly skip: readonly string[];
}

/** The end-to-end jobs, each with the project whose tests it runs. */
const endToEndJobs = {
  'cli-e2e': 'generator-cli-e2e',
  'ui-e2e': 'generator-ui-e2e',
  'parser-ui-e2e': 'parser-ui-e2e',
} as const;

/** Files that no Nx project reads. The job `repository` checks them in every pull request. */
const repositoryFiles = [
  /\.md$/,
  /^docs\//,
  /^\.(?:claude|githooks)\//,
  /^(?:LICENSE|cspell\.json|knip\.json|\.git\w+|\.prettier\w+)$/,
  // Only for the privacy check, which runs before a push.
  /^libs\/generator\/templates\/.+\/allowed\.txt$/,
];

/** Finds the changed files that are in no project and not known to be harmless, such as a new configuration file. */
export function findUnownedFiles(files: readonly string[], projectRoots: readonly string[]): string[] {
  return files.filter(
    (file) =>
      projectRoots.every((root) => path.posix.relative(root, file).startsWith('..')) &&
      repositoryFiles.every((pattern) => !pattern.test(file)),
  );
}

/** Assigns the affected projects to the jobs and names the jobs that have nothing to do. */
export function decideScope(affected: readonly string[], pythonProjects: readonly string[]): CiScope {
  const python = affected.filter((project) => pythonProjects.includes(project));
  // The jobs of the browser tests build the site. Here it would build both apps for a change of one.
  const typescript = affected.filter((project) => !python.includes(project) && project !== 'site');
  const idleJobs = Object.entries(endToEndJobs).filter(([, project]) => !affected.includes(project));
  return {
    typescript,
    python,
    skip: [
      ...(typescript.length === 0 ? ['typescript'] : []),
      ...(python.length === 0 ? ['python'] : []),
      ...idleJobs.map(([job]) => job),
    ],
  };
}

/** Runs a program and returns what it prints. */
export type Run = (program: string, options: readonly string[]) => string;

/** Asks Nx what the change since a commit affects. Without a commit, everything counts as changed. */
export function readScope(base: string, projectRoots: readonly string[], run: Run): CiScope {
  const showProjects = (...options: string[]): string[] =>
    JSON.parse(run('npx', ['nx', 'show', 'projects', '--json', ...options])) as string[];
  const isUnknown = (file: string): boolean => showProjects('--affected', '--files', file).length === 0;

  // Without renames, so that the old place of a moved file counts too.
  const diff = base === '' ? '' : run('git', ['diff', '--name-only', '--no-renames', '-z', base, 'HEAD']);
  const unownedFiles = findUnownedFiles(diff.split('\0').filter(Boolean), projectRoots);
  // Nobody can say what a file affects that neither Nx nor this script knows.
  const isEverything = base === '' || unownedFiles.some((file) => isUnknown(file));
  const affected = isEverything ? showProjects() : showProjects('--affected', '--base', base, '--head', 'HEAD');
  return decideScope(affected, showProjects('--projects', 'tag:type:python'));
}
