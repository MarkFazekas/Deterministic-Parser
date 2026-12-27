import { beforeEach, expect, it, vi } from 'vitest';

beforeEach(() => {
  vi.resetModules();

  return () => {
    vi.restoreAllMocks();
    process.exitCode = undefined;
  };
});

async function runMain(...args: string[]): Promise<{ output: string; error: string }> {
  vi.spyOn(process, 'argv', 'get').mockReturnValue(['node', 'main.mjs', ...args]);
  const output = vi.spyOn(process.stdout, 'write').mockReturnValue(true);
  const error = vi.spyOn(process.stderr, 'write').mockReturnValue(true);

  await import('./main');

  return { output: output.mock.calls.join(''), error: error.mock.calls.join('') };
}

it('writes the result to the standard output and exits with 0', async () => {
  const { output, error } = await runMain('help');

  expect(output).toContain('Usage:');
  expect(error).toBe('');
  expect(process.exitCode).toBe(0);
});

it('writes problems to the standard error and exits with their code', async () => {
  const { output, error } = await runMain('unknown');

  expect(output).toBe('');
  expect(error).toContain('Unknown command: unknown');
  expect(process.exitCode).toBe(2);
});
