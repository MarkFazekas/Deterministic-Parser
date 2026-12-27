import { Service } from '@angular/core';

/** Knows which file the user chose last, on any page, because a slower file must not replace a later choice. */
@Service()
export class LatestLoad {
  private latest: File | undefined;

  /** Starts a load and returns whether it is still the latest one, to be asked when the file has been read. */
  start(file: File): () => boolean {
    this.latest = file;
    return () => this.latest === file;
  }
}
