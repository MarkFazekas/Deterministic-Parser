import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, computed, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { InputField } from '@generator/form';

/** One field of each entry. */
export interface EntryCell<Entry> {
  readonly key: keyof Entry;
  readonly label: string;
  readonly kind?: 'text' | 'lines' | 'number' | 'date';
  readonly hint?: string;
  readonly unit?: string;
  readonly important?: string;
  /** Whether the field has a line of its own. */
  readonly isWide?: boolean;
}

/** A list whose entries have only texts: the items, the erasure codes or the offers. Every entry here is printed. */
@Component({
  selector: 'gen-entry-list',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './entry-list.html',
  styleUrl: './entry-list.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EntryList<Entry extends object> {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly entries = input.required<FieldTree<readonly Entry[]>>();
  /** What an entry is called, such as `Item`. */
  readonly name = input.required<string>();
  readonly cells = input.required<readonly EntryCell<Entry>[]>();
  /** Makes an empty entry. */
  readonly create = input.required<() => Entry>();

  protected readonly lowerName = computed(() => this.name().toLowerCase());
  protected readonly rows = computed(() => [...(this.entries() as Iterable<FieldTree<Entry>>)]);

  protected fieldOf(entry: FieldTree<Entry>, key: keyof Entry): FieldTree<string> {
    // All fields of an entry are texts.
    return (entry as unknown as Readonly<Record<keyof Entry, FieldTree<string>>>)[key];
  }

  protected add(): void {
    this.entries()().value.update((entries) => [...entries, this.create()()]);
    const count = this.rows().length;
    this.afterRender(() => {
      this.focusEntry(count - 1);
    });
    void this.announcer.announce(`${this.name()} ${String(count)} added`);
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.entries()().value.update((entries) => entries.toSpliced(index, 1));
    this.afterRender(() => {
      const count = this.rows().length;
      if (count === 0) {
        lastButton.focus();
      } else {
        this.focusEntry(Math.min(index, count - 1));
      }
    });
    void this.announcer.announce(`${this.name()} ${String(index + 1)} removed`);
  }

  private focusEntry(index: number): void {
    const entry = this.rows()[index];
    const [cell] = this.cells();
    if (entry !== undefined && cell !== undefined) {
      this.fieldOf(entry, cell.key)().focusBoundControl();
    }
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
