import { Service, signal } from '@angular/core';

import { type ParseOutcome, privateRequest, requestParse } from './parse-request';
import { forgetAddress, readAddress, storeAddress, toServerAddress } from './server-address';
import type { components } from './service-api';

type ServiceStatus = components['schemas']['ServiceStatus'];

/** What the browser knows about the server that the user entered. */
export type ServerStatus = 'none' | 'checking' | 'available' | 'unreachable';

const serviceName: ServiceStatus['service'] = 'deterministic-parser';

/** Long enough to answer a browser that asks for permission first. */
const checkTime = 60_000;

const noAddress = 'Enter the address of your server first. Nothing was sent.';
const notReached = 'The server cannot be reached. Nothing was sent.';
const noAnswer = 'The server did not answer.';
const givenUp: ParseOutcome = { ok: false, reason: 'The server was changed before it answered.' };

/** The parser service at the address that the user entered. Without an address, it contacts nothing. */
@Service()
export class ParserServer {
  /** The address that the user entered, or an empty text. */
  private readonly enteredAddress = signal(readAddress());
  private readonly lastStatus = signal<ServerStatus>('none');

  /** Ends the parse that is running, if there is one. */
  private running = new AbortController();

  /** Counts the checks and changes, because only the answer to the latest one says how it is now. */
  private latestCheck = 0;
  private runningCheck = Promise.resolve();

  readonly address = this.enteredAddress.asReadonly();
  readonly status = this.lastStatus.asReadonly();

  /** Uses the server at an address from now on. Returns whether the text is an address. */
  enter(text: string): boolean {
    const address = toServerAddress(text);
    if (address === undefined) {
      return false;
    }
    if (address !== this.address()) {
      this.running.abort();
    }
    storeAddress(address);
    this.enteredAddress.set(address);
    this.lastStatus.set('none');
    void this.check();
    return true;
  }

  /** Forgets the address, also in the browser. */
  remove(): void {
    this.running.abort();
    this.latestCheck += 1;
    // The next PDF must not wait for the check of the old address.
    this.runningCheck = Promise.resolve();
    forgetAddress();
    this.enteredAddress.set('');
    this.lastStatus.set('none');
  }

  /** Finds out whether the server answers, if there is an address. */
  check(): Promise<void> {
    const address = this.address();
    if (address !== '') {
      this.runningCheck = this.checkAddress(address);
    }
    return this.runningCheck;
  }

  private async checkAddress(address: string): Promise<void> {
    this.lastStatus.set('checking');
    this.latestCheck += 1;
    const thisCheck = this.latestCheck;
    const isAvailable = await isParserService(address);
    if (thisCheck === this.latestCheck) {
      this.lastStatus.set(isAvailable ? 'available' : 'unreachable');
    }
  }

  /**
   * Sends a PDF, without its name, and returns the answer. It gives up the PDF that was sent before. There is no time
   * limit, because the service lets a file wait as long as it is busy with others.
   */
  async parse(pdf: Blob): Promise<ParseOutcome> {
    this.running.abort();
    const run = new AbortController();
    this.running = run;
    // Another program may have taken the place of a server that did not answer, and must not get the PDF.
    if (this.status() !== 'available') {
      await this.checkUntilCertain();
    }
    if (run.signal.aborted) {
      return givenUp;
    }
    if (this.status() !== 'available') {
      return { ok: false, reason: this.address() === '' ? noAddress : notReached };
    }
    return this.send(pdf, run.signal);
  }

  private async send(pdf: Blob, stop: AbortSignal): Promise<ParseOutcome> {
    try {
      return await requestParse(this.address(), pdf, stop);
    } catch {
      return stop.aborted ? givenUp : await this.explainFailure();
    }
  }

  /** Waits for the check that is running, or a new one, and for every check that the user starts meanwhile. */
  private async checkUntilCertain(): Promise<void> {
    let latest = this.status() === 'checking' ? this.runningCheck : this.check();
    await latest;
    while (latest !== this.runningCheck) {
      latest = this.runningCheck;
      await latest;
    }
  }

  /** Finds out whether the server is gone or only this connection. */
  private async explainFailure(): Promise<ParseOutcome> {
    await this.checkUntilCertain();
    const reason = this.status() === 'available' ? 'The connection to the server broke off. Try again.' : noAnswer;
    return { ok: false, reason };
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
