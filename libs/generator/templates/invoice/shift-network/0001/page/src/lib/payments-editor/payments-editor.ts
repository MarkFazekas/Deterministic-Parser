import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { describeDate, InputField } from '@generator/form';

import { createPayment, type PaymentData } from '../invoice-data';
import { labels } from '../labels';

/** The payments made. Every row is printed, so a new form has none. */
@Component({
  selector: 'gen-payments-editor',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './payments-editor.html',
  styleUrl: './payments-editor.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PaymentsEditor {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly payments = input.required<FieldTree<readonly PaymentData[]>>();
  /** The date of each payment as it is printed. */
  readonly printedDates = input.required<readonly string[]>();
  readonly currency = input.required<string>();

  protected readonly labels = labels;
  protected readonly describeDate = describeDate;

  protected add(): void {
    this.payments()().value.update((payments) => [...payments, createPayment()]);
    const count = this.payments().length;
    this.afterRender(() => {
      this.payments()[count - 1]?.date().focusBoundControl();
    });
    this.announce(count, 'added');
  }

  protected remove(index: number, endButton: MatButton): void {
    this.payments()().value.update((payments) => payments.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.payments()[Math.min(index, this.payments().length - 1)];
      if (next === undefined) {
        endButton.focus();
      } else {
        next.date().focusBoundControl();
      }
    });
    this.announce(index + 1, 'removed');
  }

  private announce(position: number, change: string): void {
    void this.announcer.announce(`Payment ${String(position)} ${change}`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
