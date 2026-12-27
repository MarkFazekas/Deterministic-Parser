import { LiveAnnouncer } from '@angular/cdk/a11y';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';
import { Router } from '@angular/router';

import { offeredTemplates } from '../../offered-template';
import { LatestLoad } from '../latest-load';
import { LoadedDocument } from '../loaded-document';
import { readDocumentFile } from '../read-document-file';
import { type Refusal, RefusalMessage } from '../refusal/refusal';

/** Opens a saved document with its template. A file that cannot be used leaves the open page alone. */
@Component({
  selector: 'gen-load-button',
  imports: [MatButton, RefusalMessage],
  templateUrl: './load-button.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LoadButton {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly latestLoad = inject(LatestLoad);
  private readonly router = inject(Router);
  private readonly templates = inject(offeredTemplates);

  protected readonly refusal = signal<Refusal | undefined>(undefined);

  protected async load(picker: HTMLInputElement): Promise<void> {
    const [file] = picker.files ?? [];
    if (!file) {
      return;
    }
    // Otherwise the browser would not report the same file again.
    picker.value = '';
    this.refusal.set(undefined);
    const isLatest = this.latestLoad.start(file);
    const reading = await readDocumentFile(file, this.templates);
    if (!isLatest()) {
      return;
    }
    if (!reading.ok) {
      this.refusal.set(reading.refusal);
      return;
    }
    const isOpen = await this.router.navigateByUrl(`/${reading.path}`, {
      // eslint-disable-next-line id-denylist -- the name of the router
      info: new LoadedDocument(reading.document),
      onSameUrlNavigation: 'reload',
    });
    if (isOpen) {
      await this.announcer.announce(`${file.name} loaded`);
    }
  }
}
