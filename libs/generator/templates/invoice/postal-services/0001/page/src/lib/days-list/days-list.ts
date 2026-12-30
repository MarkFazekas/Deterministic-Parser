import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { InputField } from '@generator/form';

import { createDay, type DayData } from '../invoice-data';
import { labels } from '../labels';

/** The days of one post office. Every one here is printed. */
@Component({
  selector: 'gen-days-list',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './days-list.html',
  styleUrl: './days-list.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DaysList {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly days = input.required<FieldTree<readonly DayData[]>>();
  /** The number of the post office, counted from 1, by which a screen reader tells the buttons apart. */
  readonly office = input.required<number>();
  /** The code of the currency. */
  readonly currency = input.required<string>();

  protected readonly labels = labels;

  protected add(): void {
    this.days()().value.update((days) => [...days, createDay()]);
    const count = this.days().length;
    this.afterRender(() => {
      this.days()[count - 1]?.date().focusBoundControl();
    });
    void this.announcer.announce(`Day ${String(count)} added`);
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.days()().value.update((days) => days.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.days()[Math.min(index, this.days().length - 1)];
      if (next === undefined) {
        lastButton.focus();
      } else {
        next.date().focusBoundControl();
      }
    });
    void this.announcer.announce(`Day ${String(index + 1)} removed`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
