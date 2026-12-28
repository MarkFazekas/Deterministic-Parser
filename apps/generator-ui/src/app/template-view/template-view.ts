import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { MatDialog } from '@angular/material/dialog';
import { Router, RouterOutlet } from '@angular/router';
import type { TemplatePage } from '@generator/shared';
import { firstValueFrom } from 'rxjs';

import { writeDocument } from '../document-file/document-text';
import { FilePanel } from '../document-file/file-panel/file-panel';
import { LoadedDocument } from '../document-file/loaded-document';
import type { TemplateForm } from '../offered-template';
import { PdfPanel } from '../pdf-panel/pdf-panel';
import { LeaveDialog } from './leave-dialog/leave-dialog';

/** The page of a template, with what the shell adds to every page. Asks before unsaved changes are lost. */
@Component({
  selector: 'gen-template-view',
  imports: [FilePanel, PdfPanel, RouterOutlet],
  templateUrl: './template-view.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(window:beforeunload)': 'warnBeforeUnload($event)' },
})
export class TemplateView {
  private readonly dialog = inject(MatDialog);

  /** Read at once, because the navigation is over when the page of the template is there. */
  private readonly brought = inject(Router).currentNavigation()?.extras.info;

  /** Comes from the resolver of the route. */
  readonly form = input.required<TemplateForm>();

  protected readonly page = signal<TemplatePage | undefined>(undefined);

  /** The document as it was opened or last saved. */
  protected savedText = '';

  /** The errors of the untouched page, such as a required field that is still empty. */
  private openedErrors = '';

  /** The open question, so that a second press of the Back button does not ask again. */
  private question: Promise<boolean> | undefined;

  protected open(page: TemplatePage): void {
    if (this.brought instanceof LoadedDocument) {
      page.loadDocument(this.brought.document);
    }
    this.savedText = writeDocument(page.toDocument());
    this.openedErrors = JSON.stringify(page.listErrors());
    this.page.set(page);
  }

  protected warnBeforeUnload(event: Event): void {
    if (this.hasUnsavedChanges()) {
      event.preventDefault();
    }
  }

  /** Lets the router leave this page if nothing would be lost, or if the user agrees. */
  confirmLeaving(): boolean | Promise<boolean> {
    return !this.hasUnsavedChanges() || (this.question ??= this.ask());
  }

  /** The document does not show an unfinished date, but the errors do. */
  private hasUnsavedChanges(): boolean {
    const page = this.page();
    if (page === undefined) {
      return false;
    }
    const errors = page.listErrors();
    const hasNewErrors = errors.length > 0 && JSON.stringify(errors) !== this.openedErrors;
    return hasNewErrors || writeDocument(page.toDocument()) !== this.savedText;
  }

  private async ask(): Promise<boolean> {
    // Not closed by the navigation, which waits for the answer.
    const dialog = this.dialog.open(LeaveDialog, { role: 'alertdialog', closeOnNavigation: false });
    const answer = await firstValueFrom<unknown, boolean>(dialog.afterClosed(), { defaultValue: false });
    this.question = undefined;
    return answer === true;
  }
}
