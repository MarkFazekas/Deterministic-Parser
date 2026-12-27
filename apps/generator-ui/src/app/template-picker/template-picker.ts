import { ChangeDetectionStrategy, Component, input } from '@angular/core';
import { MatListItem, MatNavList } from '@angular/material/list';
import { RouterLink } from '@angular/router';

import type { OfferedTemplate } from '../offered-template';

/** Start page: the templates to choose from, or a note while there is none. */
@Component({
  selector: 'gen-template-picker',
  imports: [MatListItem, MatNavList, RouterLink],
  templateUrl: './template-picker.html',
  styleUrl: './template-picker.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TemplatePicker {
  /** Comes from the data of the route. */
  readonly templates = input.required<readonly OfferedTemplate[]>();
}
