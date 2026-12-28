/** Long enough for a browser that asks the user for a folder first. */
const downloadTime = 60_000;

/** Gives the user a file through the downloads of the browser. */
export function downloadFile(file: Blob, fileName: string): void {
  const url = URL.createObjectURL(file);
  const link = document.createElement('a');
  link.href = url;
  link.download = fileName;
  link.click();
  setTimeout(() => {
    URL.revokeObjectURL(url);
  }, downloadTime);
}
