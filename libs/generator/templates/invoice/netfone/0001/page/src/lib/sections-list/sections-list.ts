import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';
import { InputField } from '@generator/form';

import { createSection, type SectionData } from '../invoice-data';
import { ItemsList } from '../items-list/items-list';
import { labels } from '../labels';

/** The sections of the table, each with its headings and its items. */
@Component({
  selector: 'gen-sections-list',
  imports: [InputField, ItemsList, MatButton],
  templateUrl: './sections-list.html',
  styleUrl: './sections-list.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SectionsList {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly sections = input.required<FieldTree<readonly SectionData[]>>();
  /** The code of the currency. */
  readonly currency = input.required<string>();

  protected readonly labels = labels;

  protected add(): void {
    this.sections()().value.update((sections) => [...sections, createSection()]);
    const count = this.sections().length;
    this.afterRender(() => {
      this.sections()[count - 1]?.contractNumber().focusBoundControl();
    });
    void this.announcer.announce(`Section ${String(count)} added`);
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.sections()().value.update((sections) => sections.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.sections()[Math.min(index, this.sections().length - 1)];
      if (next === undefined) {
        lastButton.focus();
      } else {
        next.contractNumber().focusBoundControl();
      }
    });
    void this.announcer.announce(`Section ${String(index + 1)} removed`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
