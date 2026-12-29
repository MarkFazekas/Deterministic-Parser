import path from 'node:path';

import { findTemplates, findTestedVersions, selectTests } from './template-tests.ts';

/** What a pull request makes the CI check. */
export interface CiScope {
  /** Projects of the job `typescript`. */
  readonly typescript: readonly string[];
  /** Projects of the job `python`. */
  readonly python: readonly string[];
  /** Jobs that nothing in the change can affect. Every other job must succeed. */
  readonly skip: readonly string[];
  /** A pattern for the end-to-end tests of the generator that nothing in the change can affect; empty for none. */
  readonly skippedTests: string;
  /** The parts into which the other end-to-end tests of the generator are divided, such as `1/3`. */
  readonly testParts: readonly string[];
}

/** Every template version brings about half a minute of tests to each end-to-end job, whose limit is 10 minutes. */
const versionsPerPart = 7;

/** The end-to-end jobs, each with the project whose tests it runs. */
const endToEndJobs = {
  'cli-e2e': 'generator-cli-e2e',
  'ui-e2e': 'generator-ui-e2e',
  'parser-ui-e2e': 'parser-ui-e2e',
} as const;

/** The projects whose tests can be selected by template. */
const generatorTests: ReadonlySet<string> = new Set(['generator-cli-e2e', 'generator-ui-e2e']);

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
export function decideScope(
  affected: readonly string[],
  pythonProjects: readonly string[],
): Omit<CiScope, 'skippedTests' | 'testParts'> {
  const python = affected.filter((project) => pythonProjects.includes(project));
  // The jobs of the browser tests build the site. Here it would build both apps for a change of one.
  const typescript = affected.filter((project) => !python.includes(project) && project !== 'site');
  const idleJobs = Object.entries(endToEndJobs).filter(([, project]) => !affected.includes(project));
  return {
    typescript,
    python,
    skip: [
      ...(typescript.length === 0 ? ['typescript'] : []),
      ...(python.length === 0 ? ['python', 'python-coverage'] : []),
      ...idleJobs.map(([job]) => job),
    ],
  };
}

/** Runs a program and returns what it prints. */
export type Run = (program: string, options: readonly string[]) => string;

/** Asks Nx what the change since a commit affects. Without a commit, everything counts as changed. */
export function readScope(base: string, projectRoots: readonly string[], run: Run): CiScope {
  // Without renames, so that the old place of a moved file counts too.
  const diff = base === '' ? '' : run('git', ['diff', '--name-only', '--no-renames', '-z', base, 'HEAD']);
  const changedFiles = diff.split('\0').filter(Boolean);
  const unownedFiles = findUnownedFiles(changedFiles, projectRoots);
  // Nobody can say what a file affects that neither Nx nor this script knows.
  const isEverything = base === '' || unownedFiles.some((file) => showAffected(run, [file]).length === 0);
  const affected = isEverything ? showProjects(run) : showProjects(run, '--affected', '--base', base, '--head', 'HEAD');
  const files = run('git', ['ls-files', '-z']).split('\0');
  const skippedTests = isEverything ? '' : findSkippedTests(base, files, changedFiles, run);
  return {
    ...decideScope(affected, showProjects(run, '--projects', 'tag:type:python')),
    skippedTests,
    testParts: divideTests(findTestedVersions(files, skippedTests).length),
  };
}

/** Names the parts for the tests of some template versions, as Playwright expects them. */
function divideTests(versions: number): string[] {
  const count = Math.max(1, Math.ceil(versions / versionsPerPart));
  return Array.from({ length: count }, (_, index) => `${String(index + 1)}/${String(count)}`);
}

function findSkippedTests(base: string, files: readonly string[], changedFiles: readonly string[], run: Run): string {
  const { sharedFiles, skippedTests } = selectTests(findTemplates([...files, ...changedFiles]), changedFiles, (file) =>
    readChangedLines(run('git', ['diff', '--unified=0', '--no-renames', base, 'HEAD', '--', file])),
  );
  return showAffected(run, sharedFiles).some((project) => generatorTests.has(project)) ? '' : skippedTests;
}

function showProjects(run: Run, ...options: string[]): string[] {
  return JSON.parse(run('npx', ['nx', 'show', 'projects', '--json', ...options])) as string[];
}

function showAffected(run: Run, files: readonly string[]): string[] {
  return files.length === 0 ? [] : showProjects(run, '--affected', '--files', files.join(','));
}

/** The added and removed lines of a diff, without its header. */
function readChangedLines(diff: string): string[] {
  const lines = diff.slice(diff.indexOf('\n@@')).split('\n');
  return lines.filter((line) => /^[+-]/.test(line)).map((line) => line.slice(1));
}
