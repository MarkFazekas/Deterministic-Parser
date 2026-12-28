import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { describeDate, InputField } from '@generator/form';

import { labels } from '../labels';
import { type ActivityData, createActivity } from '../transaction-data';

/** The steps of the payment. Every row is printed, so a new form has none. */
@Component({
  selector: 'gen-activities-editor',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './activities-editor.html',
  styleUrl: './activities-editor.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ActivitiesEditor {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly activities = input.required<FieldTree<readonly ActivityData[]>>();
  /** The date of each step as it is printed. */
  readonly printedDates = input.required<readonly string[]>();
  readonly currency = input.required<string>();

  protected readonly labels = labels;
  protected readonly describeDate = describeDate;

  protected add(): void {
    this.activities()().value.update((activities) => [...activities, createActivity()]);
    const count = this.activities().length;
    this.afterRender(() => {
      this.activities()[count - 1]?.date().focusBoundControl();
    });
    this.announce(count, 'added');
  }

  protected remove(index: number, endButton: MatButton): void {
    this.activities()().value.update((activities) => activities.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.activities()[Math.min(index, this.activities().length - 1)];
      if (next === undefined) {
        endButton.focus();
      } else {
        next.date().focusBoundControl();
      }
    });
    this.announce(index + 1, 'removed');
  }

  private announce(position: number, change: string): void {
    void this.announcer.announce(`Step ${String(position)} ${change}`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
