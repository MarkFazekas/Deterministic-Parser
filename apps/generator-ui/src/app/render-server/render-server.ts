import { Service, signal } from '@angular/core';

import { forgetAddress, readAddress, storeAddress, toServerAddress } from './server-address';

/** What the browser knows about the server that the user entered. */
export type ServerStatus = 'none' | 'checking' | 'available' | 'unreachable';

/** The PDF, or why there is none. */
export type PdfOutcome = { readonly ok: true; readonly pdf: Blob } | { readonly ok: false; readonly reason: string };

/** Long enough to answer a browser that asks for permission first. */
const checkTime = 60_000;

/** The server gives up after 30 seconds for the upload and 30 for the PDF. */
const renderTime = 70_000;

/** Nothing about the user or the page goes along, and no other server can take the place of this one. */
const privateRequest: RequestInit = {
  cache: 'no-store',
  credentials: 'omit',
  redirect: 'error',
  referrerPolicy: 'no-referrer',
};

/** The server that makes PDFs with one click. Without an address, it contacts nothing. */
@Service()
export class RenderServer {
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
    // The button of an open form does not disappear for the time of another look.
    if (this.status() !== 'available') {
      this.lastStatus.set('checking');
    }
    this.latestCheck += 1;
    const thisCheck = this.latestCheck;
    const isAvailable = await isRenderServer(address);
    if (thisCheck === this.latestCheck) {
      this.lastStatus.set(isAvailable ? 'available' : 'unreachable');
    }
  }

  /** Sends the text of an input document and returns its PDF. */
  async makePdf(text: string): Promise<PdfOutcome> {
    const address = this.address();
    try {
      const response = await fetch(`${address}/pdf`, {
        ...privateRequest,
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: text,
        signal: AbortSignal.timeout(renderTime),
      });
      return response.ok ? { ok: true, pdf: await response.blob() } : { ok: false, reason: await readReason(response) };
    } catch {
      if (address === this.address()) {
        this.latestCheck += 1;
        this.lastStatus.set('unreachable');
      }
      return { ok: false, reason: 'The render server did not answer.' };
    }
  }
}

/** Another program can listen at the same address, so the answer has to name the service. */
async function isRenderServer(address: string): Promise<boolean> {
  try {
    const answer = await readJson(fetch(`${address}/`, { ...privateRequest, signal: AbortSignal.timeout(checkTime) }));
    return (answer as { readonly service?: unknown } | null)?.service === 'generator-render-server';
  } catch {
    return false;
  }
}

async function readJson(request: Promise<Response>): Promise<unknown> {
  const response = await request;
  return response.json();
}

async function readReason(response: Response): Promise<string> {
  try {
    const { problems } = (await response.json()) as { readonly problems: readonly { readonly message: string }[] };
    return problems.map(({ message }) => `${message}.`).join(' ');
  } catch {
    return 'The render server refused the document.';
  }
}
