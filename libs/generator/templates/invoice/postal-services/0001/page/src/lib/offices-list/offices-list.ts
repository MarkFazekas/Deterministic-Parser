import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';
import { InputField } from '@generator/form';

import { DaysList } from '../days-list/days-list';
import { createOffice, type OfficeData } from '../invoice-data';
import { labels } from '../labels';

/** The post offices, each with its period, its values and its days. */
@Component({
  selector: 'gen-offices-list',
  imports: [DaysList, InputField, MatButton],
  templateUrl: './offices-list.html',
  styleUrl: './offices-list.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OfficesList {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly offices = input.required<FieldTree<readonly OfficeData[]>>();
  /** The code of the currency. */
  readonly currency = input.required<string>();

  protected readonly labels = labels;

  protected add(): void {
    this.offices()().value.update((offices) => [...offices, createOffice()]);
    const count = this.offices().length;
    this.afterRender(() => {
      this.offices()[count - 1]?.name().focusBoundControl();
    });
    void this.announcer.announce(`Post office ${String(count)} added`);
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.offices()().value.update((offices) => offices.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.offices()[Math.min(index, this.offices().length - 1)];
      if (next === undefined) {
        lastButton.focus();
      } else {
        next.name().focusBoundControl();
      }
    });
    void this.announcer.announce(`Post office ${String(index + 1)} removed`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
