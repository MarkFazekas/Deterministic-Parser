import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** A calculated amount as it is printed. */
interface TotalLine {
  readonly label: string;
  readonly value: string;
}

/** The calculated totals, written as in the document. Nobody can edit them. */
@Component({
  selector: 'gen-totals',
  templateUrl: './totals.html',
  styleUrl: './totals.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Totals {
  /** The last one is the final total, which stands out. */
  readonly lines = input.required<readonly TotalLine[]>();
  /** Whether a number is wrong, so that the totals will still change. */
  readonly preliminary = input.required<boolean>();
}
