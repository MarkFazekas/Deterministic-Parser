import { beforeEach, expect, it, vi } from 'vitest';

beforeEach(() => {
  vi.resetModules();

  return () => {
    vi.restoreAllMocks();
    process.exitCode = undefined;
  };
});

async function runMain(...args: string[]): Promise<string> {
  vi.spyOn(process, 'argv', 'get').mockReturnValue(['node', 'main.ts', ...args]);
  const write = vi.spyOn(process.stdout, 'write').mockReturnValue(true);
  await import('./main.ts');
  return write.mock.calls.join('');
}

it.each([
  { args: [], exitCode: 0, output: 'Usage:' },
  { args: ['help'], exitCode: 0, output: 'Usage:' },
  { args: ['unknown'], exitCode: 2, output: 'Usage:' },
  { args: ['measure'], exitCode: 2, output: 'Expected: <PDF file>' },
])('exits with $exitCode for $args', async ({ args, exitCode, output }) => {
  expect(await runMain(...args)).toContain(output);
  expect(process.exitCode).toBe(exitCode);
});
