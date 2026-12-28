import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import type { ReadonlyFieldTree } from '@angular/forms/signals';
import { MatButton } from '@angular/material/button';

/** An important field that is still empty, or a list or group without any value. */
interface EmptyField {
  readonly label: string;
  readonly field: ReadonlyFieldTree<unknown>;
}

/** Lists what is wrong or still empty in the whole form, and leads to it. An empty field blocks nothing. */
@Component({
  selector: 'gen-open-points',
  imports: [MatButton],
  templateUrl: './open-points.html',
  styleUrl: './open-points.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class OpenPoints {
  readonly form = input.required<ReadonlyFieldTree<unknown>>();
  readonly missing = input.required<readonly EmptyField[]>();

  /** What the form makes, in the plural, such as `invoices`. */
  readonly documents = input.required<string>();

  protected readonly errors = computed(() => this.form()().errorSummary());

  protected focusFirstError(): void {
    this.errors()[0]?.fieldTree().focusBoundControl();
  }
}
