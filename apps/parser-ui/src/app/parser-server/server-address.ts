/** The only entry that this page leaves in the browser. The page of the generator shares its storage. */
const storageKey = 'parser-server';

/** Turns what a user types, such as `localhost:4281`, into the address of a server. */
export function toServerAddress(text: string): string | undefined {
  const typed = text.trim();
  // A browser would take a space, or a protocol without both slashes, as a part of the name of the server.
  if (/\s|^[a-z]+:(?!\/\/|\d)/i.test(typed)) {
    return undefined;
  }
  const url = URL.parse(/^[a-z]+:\/\//i.test(typed) ? typed : `http://${typed}`);
  return url !== null && /^https?:$/.test(url.protocol) ? url.origin : undefined;
}

/** The stored address, or an empty text. Whatever else is stored under its name is no address. */
export function readAddress(): string {
  try {
    return toServerAddress(localStorage.getItem(storageKey) ?? '') ?? '';
  } catch {
    return ''; // A browser can forbid the storage.
  }
}

/** Keeps the address for the next visit, if the browser allows it. */
export function storeAddress(address: string): void {
  try {
    localStorage.setItem(storageKey, address);
  } catch {
    // It still works until the page is closed.
  }
}

/** Removes the address from the browser. */
export function forgetAddress(): void {
  try {
    localStorage.removeItem(storageKey);
  } catch {
    // Then nothing was stored.
  }
}
