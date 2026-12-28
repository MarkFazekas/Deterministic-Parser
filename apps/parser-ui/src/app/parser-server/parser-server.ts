import { Service, signal } from '@angular/core';

import { forgetAddress, readAddress, storeAddress, toServerAddress } from './server-address';
import type { components } from './service-api';

type ServiceStatus = components['schemas']['ServiceStatus'];

/** What the browser knows about the server that the user entered. */
export type ServerStatus = 'none' | 'checking' | 'available' | 'unreachable';

const serviceName: ServiceStatus['service'] = 'deterministic-parser';

/** Long enough to answer a browser that asks for permission first. */
const checkTime = 60_000;

/** Nothing about the user or the page goes along, and no other server can take the place of this one. */
const privateRequest: RequestInit = {
  cache: 'no-store',
  credentials: 'omit',
  redirect: 'error',
  referrerPolicy: 'no-referrer',
};

/** The parser service at the address that the user entered. Without an address, it contacts nothing. */
@Service()
export class ParserServer {
  /** The address that the user entered, or an empty text. */
  private readonly enteredAddress = signal(readAddress());
  private readonly lastStatus = signal<ServerStatus>('none');

  /** Counts the checks and changes, because only the answer to the latest one says how it is now. */
  private latestCheck = 0;

  readonly address = this.enteredAddress.asReadonly();
  readonly status = this.lastStatus.asReadonly();

  /** Uses the server at an address from now on. Returns whether the text is an address. */
  enter(text: string): boolean {
    const address = toServerAddress(text);
    if (address === undefined) {
      return false;
    }
    storeAddress(address);
    this.enteredAddress.set(address);
    this.lastStatus.set('none');
    void this.check();
    return true;
  }

  /** Forgets the address, also in the browser. */
  remove(): void {
    this.latestCheck += 1;
    forgetAddress();
    this.enteredAddress.set('');
    this.lastStatus.set('none');
  }

  /** Finds out whether the server answers, if there is an address. */
  async check(): Promise<void> {
    const address = this.address();
    if (address === '') {
      return;
    }
    this.lastStatus.set('checking');
    this.latestCheck += 1;
    const thisCheck = this.latestCheck;
    const isAvailable = await isParserService(address);
    if (thisCheck === this.latestCheck) {
      this.lastStatus.set(isAvailable ? 'available' : 'unreachable');
    }
  }
}

/** Another program can listen at the same address, so the answer has to name the service. */
async function isParserService(address: string): Promise<boolean> {
  try {
    const answer = await readJson(fetch(`${address}/`, { ...privateRequest, signal: AbortSignal.timeout(checkTime) }));
    return (answer as Partial<ServiceStatus> | null)?.service === serviceName;
  } catch {
    return false;
  }
}

async function readJson(request: Promise<Response>): Promise<unknown> {
  const response = await request;
  return response.json();
}
