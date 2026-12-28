import { spawn } from 'node:child_process';
import { once } from 'node:events';
import path from 'node:path';

const workspace = path.join(import.meta.dirname, '../../..');

/** The real service, with the real parser. */
const realService = ['deterministic-parser-api'];

/**
 * The same service with a parser that gives prepared answers, for what the schemas cannot bring about yet. It comes from
 * the tests of the service; the body of a request names the answer, and any other body makes the service fail.
 */
const preparedService = ['python', 'apps/parser-api/tests/serve_answers.py'];

/** A running parser service. */
export interface RunningService {
  readonly address: string;
  /** Ends the service, as if the user had closed its window. */
  readonly stop: () => Promise<void>;
}

/** Starts a service that answers the pages of one origin. */
export async function startService(kind: 'real' | 'prepared', origin: string): Promise<RunningService> {
  const program = kind === 'real' ? realService : preparedService;
  // eslint-disable-next-line sonarjs/no-os-command-from-path -- uv is wherever the user has installed it
  const service = spawn('uv', ['run', '--locked', ...program, 'serve', '--port', '0', '--origin', origin], {
    cwd: workspace,
    stdio: ['ignore', 'pipe', 'inherit'],
  });
  const exit = once(service, 'exit');
  const [output] = (await Promise.race([once(service.stdout, 'data'), exit])) as [unknown];
  const address = /http:\S+/.exec(String(output))?.[0];
  if (address === undefined) {
    throw new Error(`The service did not start: ${String(output)}`);
  }
  return {
    address,
    stop: async () => {
      service.kill('SIGINT');
      await exit;
    },
  };
}
