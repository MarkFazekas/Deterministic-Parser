import type { JSHandle, Page } from '@playwright/test';

/** What the browser was about to print. */
export interface Printout {
  /** The whole document of the frame. */
  readonly html: string;
  /** The titles of the frame and of the page, because browsers differ in which one they suggest as the file name. */
  readonly titles: readonly string[];
}

/** Collects the documents that frames of the open page really send to print, until the page is reloaded. */
export function recordPrintouts(page: Page): Promise<JSHandle<readonly Printout[]>> {
  // Not in an init script, which the browser would also try to run in the frame without scripts.
  return page.evaluateHandle(() => {
    const printouts: Printout[] = [];
    const watch = ({ target }: Event): void => {
      if (!(target instanceof HTMLIFrameElement)) {
        return;
      }
      const { contentDocument: printed, contentWindow } = target;
      // The browser sends `beforeprint` only when it does print, not when a sandbox makes it ignore the call.
      contentWindow?.addEventListener('beforeprint', () => {
        printouts.push({
          html: printed?.documentElement.outerHTML ?? '',
          titles: [printed?.title ?? '', document.title],
        });
      });
    };
    document.addEventListener('load', watch, { capture: true });
    return printouts;
  });
}
