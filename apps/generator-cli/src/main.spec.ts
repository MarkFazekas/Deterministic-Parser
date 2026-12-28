import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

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

it('reads a file that starts with a byte order mark', async () => {
  const folder = mkdtempSync(path.join(tmpdir(), 'generator-cli-'));
  const file = path.join(folder, 'invoice.json');
  const byteOrderMark = '\u{FEFF}'; // cspell:ignore FEFF -- a character code
  writeFileSync(file, `${byteOrderMark}{ "template": "invoice/wise-web/0001", "currency": "USD" }`);

  const { output, error } = await runMain('fill', file);
  rmSync(folder, { recursive: true });

  expect(error).toBe('');
  expect(output).toContain('INVOICE TOTAL');
});

it.each(['SIGINT', 'SIGTERM', 'SIGHUP'] as const)(
  'serves until %s arrives',
  async (signal) => {
    const running = runMain('serve', '--port', '0');
    await vi.waitFor(
      () => {
        expect(process.stdout.write).toHaveBeenCalledWith(expect.stringContaining('Press Ctrl+C to stop'));
      },
      { timeout: 30_000 },
    );
    process.emit(signal);
    await running;

    expect(process.exitCode).toBe(0);
  },
  40_000,
);
