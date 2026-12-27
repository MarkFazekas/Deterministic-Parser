import { toFileName } from './file-name';

/**
 * Prints an HTML document instead of the page, with its title as the suggested file name. Resolves when the print
 * dialog is closed, whether the user printed or not.
 */
export async function printHtml(html: string): Promise<void> {
  const frame = createFrame(html);
  const loaded = new Promise((resolve) => {
    frame.addEventListener('load', resolve, { once: true });
  });
  document.body.append(frame);
  // This includes the images.
  await loaded;
  try {
    await printWindow(frame.contentWindow);
  } finally {
    frame.remove();
  }
}

/** A frame that nobody sees. With `display: none`, browsers would print an empty page. */
function createFrame(html: string): HTMLIFrameElement {
  const frame = document.createElement('iframe');
  // No scripts. Without `allow-modals`, browsers ignore the call to print.
  frame.setAttribute('sandbox', 'allow-same-origin allow-modals');
  frame.setAttribute('aria-hidden', 'true');
  frame.tabIndex = -1;
  frame.style.cssText = 'position: fixed; width: 0; height: 0; border: 0; visibility: hidden';
  frame.srcdoc = html;
  return frame;
}

async function printWindow(printed: Window | null): Promise<void> {
  if (!printed) {
    return;
  }
  // The browser would load a font only once it draws the text. A font that fails leaves the next one of the design.
  await Promise.allSettled(Array.from(printed.document.fonts, (font) => font.load()));
  const pageTitle = document.title;
  const fileName = toFileName(printed.document.title);
  // Browsers differ in whose title they suggest.
  printed.document.title = fileName;
  document.title = fileName;
  const closed = waitForClosedDialog(printed);
  try {
    printed.print();
    await closed;
  } finally {
    restoreTitle(fileName, pageTitle);
  }
}

/**
 * Some browsers return from the print call at once, or report nothing from a frame without scripts. The page gets no
 * input while the dialog is open, so the next click or key shows that it is closed.
 */
function waitForClosedDialog(printed: Window): Promise<void> {
  return new Promise((resolve) => {
    const finish = (): void => {
      resolve();
    };
    const options = { capture: true, once: true };
    printed.addEventListener('afterprint', finish, options);
    for (const type of ['afterprint', 'click', 'keydown']) {
      addEventListener(type, finish, options);
    }
  });
}

/** Leaves the title alone if the user has opened another page in the meantime. */
function restoreTitle(fileName: string, pageTitle: string): void {
  if (document.title === fileName) {
    document.title = pageTitle;
  }
}
