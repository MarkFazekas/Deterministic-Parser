import { LiveAnnouncer } from '@angular/cdk/a11y';
import { CdkDrag, type CdkDragDrop, CdkDragHandle, CdkDropList, moveItemInArray } from '@angular/cdk/drag-drop';
import { NgTemplateOutlet } from '@angular/common';
import {
  afterNextRender,
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  Injector,
  input,
  signal,
} from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { MatMenu, MatMenuContent, MatMenuItem, MatMenuTrigger } from '@angular/material/menu';

import { InputField } from '../input-field/input-field';
import { createItem, hasWrongNumber, isItemUsed, type ItemData, listUsedRows } from './item-data';

/** The items of the invoice. There is always at least one row to type in. */
@Component({
  selector: 'gen-items-editor',
  imports: [
    NgTemplateOutlet,
    CdkDrag,
    CdkDragHandle,
    CdkDropList,
    InputField,
    MatButton,
    MatIconButton,
    MatMenu,
    MatMenuContent,
    MatMenuItem,
    MatMenuTrigger,
  ],
  templateUrl: './items-editor.html',
  styleUrl: './items-editor.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ItemsEditor {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly items = input.required<FieldTree<readonly ItemData[]>>();
  /** The items of the document as they are printed, without the unused ones. */
  readonly printed = input.required<readonly { readonly amount: string }[]>();
  /** The rows have a product number if it has a label. */
  readonly labels = input.required<ItemData>();

  /** The amount of each row; empty for an unused item and for one with a wrong number, whose amount nobody knows. */
  protected readonly rowAmounts = computed(() => {
    const rows = this.items();
    const usedRows = listUsedRows(rows().value());
    return Array.from(rows, (row, index) =>
      hasWrongNumber([row]) ? '' : (this.printed()[usedRows.indexOf(index)]?.amount ?? ''),
    );
  });

  /** The item removed last, which the user can bring back. */
  protected readonly removed = signal<{ readonly index: number; readonly item: ItemData } | undefined>(undefined);

  protected add(): void {
    this.items()().value.update((items) => [...items, this.createItem()]);
    this.focusFirstField(this.items().length - 1);
    this.announce(`Item ${String(this.items().length)} added`);
  }

  /** Lets the user type item after item: Enter goes to the next one and makes it if necessary. */
  protected goToNext(index: number): void {
    if (index + 1 < this.items().length) {
      this.focusFirstField(index + 1);
    } else {
      this.add();
    }
  }

  protected remove(index: number): void {
    const item = this.items()[index]?.().value();
    this.removed.set(item && isItemUsed(item) ? { index, item } : undefined);
    this.items()().value.update((items) => (items.length > 1 ? items.toSpliced(index, 1) : [this.createItem()]));
    this.focusFirstField(Math.min(index, this.items().length - 1));
    this.announce(`Item ${String(index + 1)} removed`);
  }

  protected restore({ index, item }: { readonly index: number; readonly item: ItemData }): void {
    this.removed.set(undefined);
    this.items()().value.update((items) =>
      // The empty row that took the place of the only item.
      items.some((other) => isItemUsed(other)) ? items.toSpliced(index, 0, item) : [item],
    );
    this.focusFirstField(Math.min(index, this.items().length - 1));
    this.announce(`Item ${String(index + 1)} restored`);
  }

  /** Moves an item and keeps the focus on its button, which the browser drops when the row changes its place. */
  protected move(from: number, to: number, moveButton: MatIconButton): void {
    this.removed.set(undefined);
    this.items()().value.update((items) => {
      const moved = [...items];
      moveItemInArray(moved, from, to);
      return moved;
    });
    this.afterRender(() => {
      moveButton.focus();
    });
    this.announce(`Item moved to position ${String(to + 1)} of ${String(this.items().length)}`);
  }

  protected drop({ previousIndex, currentIndex, item }: CdkDragDrop<unknown, unknown, MatIconButton>): void {
    if (previousIndex !== currentIndex) {
      this.move(previousIndex, currentIndex, item.data);
    }
  }

  private createItem(): ItemData {
    return createItem(this.labels().productNumber !== undefined);
  }

  private focusFirstField(index: number): void {
    this.afterRender(() => {
      const item = this.items()[index];
      (item?.productNumber ?? item?.description)?.().focusBoundControl();
    });
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }

  private announce(message: string): void {
    void this.announcer.announce(message);
  }
}
