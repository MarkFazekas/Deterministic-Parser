import { LiveAnnouncer } from '@angular/cdk/a11y';
import { afterNextRender, ChangeDetectionStrategy, Component, inject, Injector, input } from '@angular/core';
import type { FieldTree } from '@angular/forms/signals';
import { MatButton, MatIconButton } from '@angular/material/button';
import { InputField } from '@generator/form';

import type { EntryData } from '../invoice-data';

/** A list of names with their values, such as tax numbers. Every row is printed, so a new form has none. */
@Component({
  selector: 'gen-entries-editor',
  imports: [InputField, MatButton, MatIconButton],
  templateUrl: './entries-editor.html',
  styleUrl: './entries-editor.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EntriesEditor {
  private readonly announcer = inject(LiveAnnouncer);
  private readonly injector = inject(Injector);

  readonly entries = input.required<FieldTree<readonly EntryData[]>>();
  /** What one row is, in the middle of a sentence, such as `client tax number`. */
  readonly kind = input.required<string>();
  readonly nameLabel = input.required<string>();
  readonly valueLabel = input.required<string>();
  readonly nameHint = input.required<string>();

  protected add(): void {
    this.entries()().value.update((entries) => [...entries, { name: '', value: '' }]);
    const count = this.entries().length;
    this.afterRender(() => {
      this.entries()[count - 1]?.name().focusBoundControl();
    });
    this.announce(count, 'added');
  }

  protected remove(index: number, lastButton: MatButton): void {
    this.entries()().value.update((entries) => entries.toSpliced(index, 1));
    this.afterRender(() => {
      const next = this.entries()[Math.min(index, this.entries().length - 1)];
      if (next === undefined) {
        lastButton.focus();
      } else {
        next.name().focusBoundControl();
      }
    });
    this.announce(index + 1, 'removed');
  }

  private announce(position: number, change: string): void {
    void this.announcer.announce(`${this.kind()} ${String(position)} ${change}`);
  }

  private afterRender(callback: () => void): void {
    afterNextRender({ write: callback }, { injector: this.injector });
  }
}
