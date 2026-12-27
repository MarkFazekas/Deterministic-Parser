import { execSync } from 'node:child_process';
import { cpSync, readFileSync, rmSync } from 'node:fs';
import path from 'node:path';

import { expect, test } from '@playwright/test';

import { runCli } from './cli.ts';
import { findSamples } from './samples.ts';

const workspace = path.join(import.meta.dirname, '../../..');
const logo = 'libs/generator/templates/invoice/wise-classic/0001/model/src/banner/wise-logo.svg';
const input = findSamples().find(({ name }) => name === 'invoice/wise-classic/0001/samples/original-with-banner');

test('the banner works without a logo when the logo file is deleted', ({}, testInfo) => {
  // A copy inside the workspace, so that it finds the installed packages.
  const copy = testInfo.outputPath('workspace');
  for (const entry of ['tsconfig.base.json', 'apps/generator-cli', 'libs/generator']) {
    cpSync(path.join(workspace, entry), path.join(copy, entry), { recursive: true });
  }
  rmSync(path.join(copy, logo));
  const project = JSON.parse(readFileSync(path.join(copy, 'apps/generator-cli/project.json'), 'utf8')) as {
    targets: { build: { options: { command: string } } };
  };
  const command = project.targets.build.options.command.replaceAll('{projectRoot}', 'apps/generator-cli');
  const environment = {
    ...process.env,
    PATH: `${workspace}/node_modules/.bin${path.delimiter}${process.env['PATH'] ?? ''}`,
  };
  execSync(command, { cwd: copy, env: environment, stdio: 'pipe' });

  const args = ['fill', input?.input ?? ''];
  const footer = /<footer>[^]*<\/footer>/;
  const banner = footer.exec(runCli(args))?.[0];
  const bannerWithoutLogo = footer.exec(
    runCli(args, process.env, path.join(copy, 'dist/apps/generator-cli/main.mjs')),
  )?.[0];

  expect(banner).toContain('<img src="data:image/svg+xml;base64,');
  expect(bannerWithoutLogo).toContain('Send money abroad with Wise.');
  expect(bannerWithoutLogo).not.toContain('<img');
});
