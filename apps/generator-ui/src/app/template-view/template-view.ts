import { ChangeDetectionStrategy, Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import type { TemplatePage } from '@generator/shared';

import { PdfPanel } from '../pdf-panel/pdf-panel';

/** The page of a template, with what the shell adds to every page. */
@Component({
  selector: 'gen-template-view',
  imports: [PdfPanel, RouterOutlet],
  templateUrl: './template-view.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TemplateView {
  protected readonly page = signal<TemplatePage | undefined>(undefined);
}
