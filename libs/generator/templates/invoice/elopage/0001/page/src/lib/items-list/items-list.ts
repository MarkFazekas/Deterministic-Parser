import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { describeDate, InputField } from '@generator/form';

import { createItem, type ItemData } from '../invoice-data';
import { labels } from '../labels';

/** What an item prints beside its fields. */
interface PrintedItem {
  readonly amount: string;
  readonly performanceDate: string;
}

/** The items, each with its period and its discount. Every item here is printed. */
@Component({
  selector: 'gen-items-list',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './items-list.html',
  styleUrl: './items-list.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ItemsList {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly items = input.required<FieldTree<readonly ItemData[]>>();
  readonly printed = input.required<readonly PrintedItem[]>();
  /** The code of the currency. */
  readonly currency = input.required<string>();

  protected readonly labels = labels;
  protected readonly describeDate = describeDate;

  /** The amount of an item; empty while one of its numbers is wrong, because nobody knows it then. */
  protected readAmount(item: FieldTree<ItemData>, index: number): string {
    const isWrong = item.unitCost().invalid() || item.quantity().invalid();
    return isWrong ? '' : (this.printed()[index]?.amount ?? '');
  }

  protected add(): void {
    this.items()().value.update((items) => [...items, createItem()]);
    const count = this.items().length;
    this.afterRender(() => {
      this.items()[count - 1]?.description().focusBoundControl();
    });
    void this.announcer.announce(`Item ${String(count)} added`);
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.items()().value.update((items) => items.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.items()[Math.min(index, this.items().length - 1)];
      if (next === undefined) {
        lastButton.focus();
      } else {
        next.description().focusBoundControl();
      }
    });
    void this.announcer.announce(`Item ${String(index + 1)} removed`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
