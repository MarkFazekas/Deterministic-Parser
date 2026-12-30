import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { InputField } from '@generator/form';

import { createPayment, type PaymentData } from '../invoice-data';
import { labels } from '../labels';

/** The payments since the previous invoice. Every one here is printed. */
@Component({
  selector: 'gen-payments-list',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './payments-list.html',
  styleUrl: './payments-list.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PaymentsList {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly payments = input.required<FieldTree<readonly PaymentData[]>>();
  /** The code of the currency. */
  readonly currency = input.required<string>();

  protected readonly labels = labels;

  protected add(): void {
    this.payments()().value.update((payments) => [...payments, createPayment()]);
    const count = this.payments().length;
    this.afterRender(() => {
      this.payments()[count - 1]?.date().focusBoundControl();
    });
    void this.announcer.announce(`Payment ${String(count)} added`);
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.payments()().value.update((payments) => payments.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.payments()[Math.min(index, this.payments().length - 1)];
      if (next === undefined) {
        lastButton.focus();
      } else {
        next.date().focusBoundControl();
      }
    });
    void this.announcer.announce(`Payment ${String(index + 1)} removed`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
