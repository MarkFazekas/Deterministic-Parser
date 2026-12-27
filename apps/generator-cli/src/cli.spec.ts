import type { TemplateId } from '@generator/core';
import { describe, expect, it } from 'vitest';

import { type ExitCode, runCli } from './cli';

interface Outcome {
  exitCode: ExitCode;
  output: string;
  error: string;
}

function run(args: readonly string[], templates: readonly TemplateId[] = []): Outcome {
  let output = '';
  let error = '';
  const exitCode = runCli(args, {
    templates,
    writeOutput: (text) => (output += text),
    writeError: (text) => (error += text),
  });
  return { exitCode, output, error };
}

describe('list', () => {
  it('succeeds on an empty registry and keeps the notice out of the standard output', () => {
    expect(run(['list'])).toStrictEqual({ exitCode: 0, output: '', error: 'No templates available.\n' });
  });

  it('prints document type, name and version, one template per line', () => {
    const templates = [
      { documentType: 'invoice', name: 'example', version: '0001' },
      { documentType: 'invoice', name: 'example', version: '0002' },
    ];

    expect(run(['list'], templates)).toStrictEqual({
      exitCode: 0,
      output: 'invoice/example/0001\ninvoice/example/0002\n',
      error: '',
    });
  });
});

describe('help', () => {
  it.each(['help', '--help'])('%s prints the commands to the standard output', (command) => {
    const { exitCode, output, error } = run([command]);

    expect(exitCode).toBe(0);
    expect(output).toContain('list    List the available templates');
    expect(error).toBe('');
  });
});

describe('usage errors', () => {
  it.each([
    { args: [], message: 'Missing command.' },
    { args: ['lst'], message: 'Unknown command: lst' },
    { args: ['list', 'invoice', '--all'], message: 'Unexpected argument: invoice --all' },
  ])('$message', ({ args, message }) => {
    const { exitCode, output, error } = run(args);

    expect(exitCode).toBe(2);
    expect(output).toBe('');
    expect(error).toContain(`${message}\n\nUsage:`);
  });
});
