import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { MatListItem, MatListSubheaderCssMatStyler, MatNavList } from '@angular/material/list';
import { RouterLink } from '@angular/router';

import { LoadButton } from '../document-file/load-button/load-button';
import type { OfferedTemplate } from '../offered-template';
import { ServerSetting } from '../render-server/server-setting/server-setting';

/** Start page: the templates to choose from, by document type, or a note while there is none. */
@Component({
  selector: 'gen-template-picker',
  imports: [LoadButton, MatListItem, MatListSubheaderCssMatStyler, MatNavList, RouterLink, ServerSetting],
  templateUrl: './template-picker.html',
  styleUrl: './template-picker.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TemplatePicker {
  /** Comes from the data of the route. */
  readonly templates = input.required<readonly OfferedTemplate[]>();

  protected readonly groups = computed(() =>
    Array.from(
      Map.groupBy(this.templates(), ({ documentType }) => documentType),
      ([documentType, templates]) => ({ documentType, templates }),
    ),
  );
}
