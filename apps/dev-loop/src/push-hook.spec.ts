import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import path from 'node:path';

import { expect, it } from 'vitest';

import { runGit } from './run-git.ts';
import { commitAll, initRepository, makeFolder } from './testing/make-folder.ts';

const hook = path.join(import.meta.dirname, '../../../.githooks/pre-push');

it('gives the check the main branch of the remote, whatever the local note of it says', () => {
  const [remote, clone] = [makeFolder(), makeFolder()];
  initRepository(remote);
  writeFileSync(path.join(remote, 'package.json'), '{ "scripts": { "dev-loop": "echo $PRIVACY_PUBLIC_COMMIT" } }');
  commitAll(remote, 'start');
  initRepository(clone);
  runGit(clone, 'pull', '-q', remote, 'main');
  writeFileSync(path.join(clone, 'new.txt'), 'new');
  commitAll(clone, 'new');
  runGit(clone, 'update-ref', 'refs/remotes/origin/main', 'HEAD');
  const [publicCommit, head] = [remote, clone].map((folder) =>
    runGit(folder, 'rev-parse', 'HEAD').toString('utf8').trim(),
  );

  const output = execFileSync('/bin/sh', [hook, 'origin', remote], {
    cwd: clone,
    input: `refs/heads/main ${String(head)} refs/heads/work ${'0'.repeat(40)}\n`,
  });

  expect(output.toString('utf8').trim()).toBe(`${String(publicCommit)} privacy refs/heads/work`);
});
