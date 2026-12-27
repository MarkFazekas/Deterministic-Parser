import { ChangeDetectionStrategy, Component, computed, input, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';
import { fillTemplate } from '@generator/core/fill-template';
import type { Template, TemplatePage } from '@generator/shared';

import { printHtml } from './print-html';

/** Makes the PDF of the open page with the print dialog of the browser. */
@Component({
  selector: 'gen-pdf-panel',
  imports: [MatButton],
  templateUrl: './pdf-panel.html',
  styleUrl: '../panel.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PdfPanel {
  readonly page = input.required<TemplatePage>();
  readonly template = input.required<Template>();

  private isPrinting = false;

  /** Why the template refused a document in which the page found no error. */
  protected readonly problem = signal('');

  protected readonly label = computed(() => {
    const count = this.page().listErrors().length;
    if (count === 0) {
      return 'Print or save as PDF';
    }
    return count === 1 ? 'Correct 1 value to print' : `Correct ${String(count)} values to print`;
  });

  protected async print(): Promise<void> {
    const page = this.page();
    if (page.listErrors().length > 0) {
      page.focusFirstError();
      return;
    }
    const outcome = fillTemplate(this.template(), page.toDocument());
    this.problem.set(outcome.ok ? '' : outcome.problems.map(({ message }) => message).join(' '));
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
}
