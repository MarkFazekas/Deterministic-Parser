import {
  ChangeDetectionStrategy,
  Component,
  computed,
  ElementRef,
  inject,
  input,
  type OnInit,
  signal,
  viewChild,
} from '@angular/core';
import { MatButton } from '@angular/material/button';
import { checkDocument, maxFileLength } from '@generator/core/check-document';
import { fillTemplate } from '@generator/core/fill-template';
import type { Template, TemplatePage } from '@generator/shared';

import { downloadFile } from '../download-file';
import { RenderServer } from '../render-server/render-server';
import { toFileName } from './file-name';
import { printHtml } from './print-html';

/** Makes the PDF of the open page: with a render server if one answers, and always with the print dialog. */
@Component({
  selector: 'gen-pdf-panel',
  imports: [MatButton],
  templateUrl: './pdf-panel.html',
  styleUrl: './pdf-panel.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PdfPanel implements OnInit {
  protected readonly server = inject(RenderServer);

  readonly page = input.required<TemplatePage>();
  readonly template = input.required<Template>();

  private readonly downloadButton = viewChild<string, ElementRef<HTMLElement>>('downloadButton', { read: ElementRef });
  private readonly printButton = viewChild.required<string, ElementRef<HTMLElement>>('printButton', {
    read: ElementRef,
  });

  private isPrinting = false;

  /** Why the last click made no PDF, although the page found no error. */
  protected readonly problem = signal('');

  /** What happens after a click on the download button. */
  protected readonly progress = signal('');

  protected readonly printLabel = computed(() => this.describeErrors('print') ?? 'Print or save as PDF');
  protected readonly downloadLabel = computed(() => this.describeErrors('download') ?? 'Download the PDF');

  /** Looks for the server again, because it may have stopped since the last look. */
  ngOnInit(): void {
    void this.server.check();
  }

  protected async print(): Promise<void> {
    if (this.leadToError()) {
      return;
    }
    const outcome = fillTemplate(this.template(), this.page().toDocument());
    this.problem.set(outcome.ok ? '' : joinMessages(outcome.problems));
    if (!outcome.ok || this.isPrinting) {
      return;
    }
    this.isPrinting = true;
    try {
      await printHtml(outcome.html);
    } finally {
      this.isPrinting = false;
    }
  }

  protected async download(): Promise<void> {
    if (this.progress() === working || this.leadToError()) {
      return;
    }
    const document = this.page().toDocument();
    const checked = checkDocument(this.template(), document);
    const text = JSON.stringify(document);
    if (!checked.ok || text.length > maxFileLength) {
      this.problem.set(checked.ok ? 'The document is too long.' : joinMessages(checked.problems));
      return;
    }
    this.problem.set('');
    this.progress.set(working);
    const outcome = await this.server.makePdf(text);
    if (!outcome.ok) {
      this.keepFocus();
      this.progress.set('');
      this.problem.set(`No PDF was made. ${outcome.reason} Your form is unchanged.`);
      return;
    }
    const fileName = `${toFileName(checked.title)}.pdf`;
    downloadFile(outcome.pdf, fileName);
    this.progress.set(`Saved as “${fileName}” in the downloads of your browser.`);
  }

  protected async checkServer(): Promise<void> {
    // The button that was clicked is about to disappear.
    this.printButton().nativeElement.focus();
    await this.server.check();
  }

  /** Moves the focus from the download button, which disappears with the server, to the one that stays. */
  private keepFocus(): void {
    const button = this.downloadButton()?.nativeElement;
    if (this.server.status() !== 'available' && button?.matches(':focus')) {
      this.printButton().nativeElement.focus();
    }
  }

  /** Moves the focus to the first value that needs correction, if there is one. */
  private leadToError(): boolean {
    const page = this.page();
    const hasErrors = page.listErrors().length > 0;
    if (hasErrors) {
      page.focusFirstError();
    }
    return hasErrors;
  }

  private describeErrors(action: string): string | undefined {
    const count = this.page().listErrors().length;
    if (count === 0) {
      return undefined;
    }
    return count === 1 ? `Correct 1 value to ${action}` : `Correct ${String(count)} values to ${action}`;
  }
}

const working = 'Making the PDF…';

function joinMessages(problems: readonly { readonly message: string }[]): string {
  return problems.map(({ message }) => message).join(' ');
}
