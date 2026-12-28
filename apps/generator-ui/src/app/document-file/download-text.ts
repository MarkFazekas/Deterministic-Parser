/** Long enough for a browser that asks the user for a folder first. */
const downloadTime = 60_000;

/** Gives the user a file through the downloads of the browser. */
export function downloadText(text: string, fileName: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  const link = document.createElement('a');
  link.href = url;
  link.download = fileName;
  link.click();
  setTimeout(() => {
    URL.revokeObjectURL(url);
  }, downloadTime);
}
