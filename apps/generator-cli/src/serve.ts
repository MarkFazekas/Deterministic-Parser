import { parseArgs, stripVTControlCharacters } from 'node:util';

import { CliError, exitCodes } from './cli-error';
import type { CliContext } from './context';
import { type RenderServer, type ServerOptions, startRenderServer } from './render-server';
import { usageError } from './usage';

/** The published page and the one that `npm start` serves. */
const knownOrigins = ['https://markfazekas.github.io', 'http://localhost:4200'];

/** Reads the arguments of `serve`; a wrong one is a usage error. */
export function parseServerOptions(args: readonly string[]): ServerOptions {
  const { host, port, origin } = parseOptions(args);
  // Node would listen on every address.
  if (host.trim() === '') {
    throw usageError('Missing address after --host.');
  }
  if (!/^\d{1,5}$/.test(port) || Number(port) > 65_535) {
    throw usageError(`Not a port: ${port}`);
  }
  return { host, port: Number(port), origins: new Set([...knownOrigins, ...origin.map((url) => toOrigin(url))]) };
}

/** Runs the render server until the user stops it. */
export async function runServer(options: ServerOptions, context: CliContext): Promise<void> {
  const { address, isLoopback, stop } = await start(options, context);
  // Before the address is printed, because a script may stop the server as soon as it has read it.
  const stopped = context.untilStopped();
  context.writeOutput(`The render server runs at ${address}\n`);
  context.writeOutput('Enter this address on the start page of the Document Generator. Press Ctrl+C to stop.\n');
  if (!isLoopback) {
    context.writeError(
      'Warning: other machines can reach this server. It has no password, and documents travel to it unencrypted. ' +
        'Use it only in a network that you trust.\n',
    );
  }
  await stopped;
  await stop();
}

async function start(options: ServerOptions, { renderPdf, writeError }: CliContext): Promise<RenderServer> {
  try {
    return await startRenderServer(options, {
      renderPdf,
      // Playwright colours its messages. They say what went wrong with the browser and hold nothing of the document.
      reportFailure: (error) => {
        writeError(`Cannot make the PDF: ${stripVTControlCharacters(String(error))}\n`);
      },
    });
  } catch (error) {
    throw new CliError(exitCodes.usageError, `Cannot start the server: ${String(error)}`);
  }
}

function parseOptions(args: readonly string[]): { host: string; port: string; origin: string[] } {
  try {
    const { values } = parseArgs({
      args: [...args],
      options: {
        host: { type: 'string', default: '127.0.0.1' },
        port: { type: 'string', default: '4280' },
        origin: { type: 'string', multiple: true, default: [] },
      },
    });
    return values;
  } catch (error) {
    throw usageError((error as Error).message);
  }
}

/** The part of a web address that a browser sends as the origin. */
function toOrigin(address: string): string {
  const url = URL.parse(address);
  if (url === null || !/^https?:$/.test(url.protocol)) {
    throw usageError(`Not the address of a web page, such as https://example.com: ${address}`);
  }
  return url.origin;
}
