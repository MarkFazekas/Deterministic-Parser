import { once } from 'node:events';
import { type AddressInfo, createServer } from 'node:net';

/** Finds a port that nothing uses, so that the tests of several working copies can run at the same time. */
export async function findFreePort(): Promise<string> {
  const server = createServer().listen(0, '127.0.0.1');
  await once(server, 'listening');
  const { port } = server.address() as AddressInfo;
  server.close();
  await once(server, 'close');
  return String(port);
}
