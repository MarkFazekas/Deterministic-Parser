import { expect, it, vi } from 'vitest';

vi.mock('node:child_process', () => ({
  execFileSync: (_: string, options: readonly string[]) => (options.includes('--projects') ? '["b"]' : '["a","b"]'),
}));

it('prints the outputs of the job', async () => {
  const write = vi.spyOn(process.stdout, 'write').mockReturnValue(true);
  vi.spyOn(process, 'argv', 'get').mockReturnValue(['node', 'print-ci-scope.ts']);

  await import('./print-ci-scope.ts');

  expect(write).toHaveBeenCalledWith('typescript=a\npython=b\nskip=["cli-e2e","ui-e2e","parser-ui-e2e"]\n');
});
