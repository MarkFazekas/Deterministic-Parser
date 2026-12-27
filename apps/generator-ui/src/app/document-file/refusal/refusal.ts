import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** Why a file was not saved or loaded. */
export interface Refusal {
  readonly message: string;
  /** The fields or problems that it is about, if any. */
  readonly details: readonly string[];
}

/** Shows a refusal and tells it to screen readers at once. */
@Component({
  selector: 'gen-refusal',
  templateUrl: './refusal.html',
  styleUrl: './refusal.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class RefusalMessage {
  readonly refusal = input.required<Refusal | undefined>();
}
