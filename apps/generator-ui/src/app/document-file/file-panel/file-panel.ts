import { ChangeDetectionStrategy, Component, computed, input, linkedSignal, output } from '@angular/core';
import { MatButton } from '@angular/material/button';
import { checkDocument, maxFileLength } from '@generator/core/check-document';
import type { TemplatePage } from '@generator/shared';

import { downloadFile } from '../../download-file';
import { nameField } from '../../field-name';
import type { TemplateForm } from '../../offered-template';
import { toFileName } from '../../pdf-panel/file-name';
import { describeProblems } from '../describe-problems';
import { writeDocument } from '../document-text';
import { LoadButton } from '../load-button/load-button';
import { type Refusal, RefusalMessage } from '../refusal/refusal';

/** What the last click on the save button did. */
interface SaveOutcome {
  readonly fileName?: string;
  readonly refusal?: Refusal;
  /** Whether the page itself can lead to what is wrong. */
  readonly hasErrors?: boolean;
}

/** Saves the open page as a file that the CLI accepts too, and loads another one. */
@Component({
  selector: 'gen-file-panel',
  imports: [LoadButton, MatButton, RefusalMessage],
  templateUrl: './file-panel.html',
  styleUrl: '../../panel.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FilePanel {
  readonly form = input.required<TemplateForm>();
  readonly page = input.required<TemplatePage>();

  /** The text of the file that was just saved. */
  readonly saved = output<string>();

  /** Empty again as soon as the user changes anything, because it would no longer be true. */
  private readonly outcome = linkedSignal<unknown, SaveOutcome>({
    source: () => [this.page().toDocument(), this.page().listErrors()],
    computation: () => ({}),
  });

  protected readonly savedAs = computed(() => this.outcome().fileName);
  protected readonly refusal = computed(() => this.outcome().refusal);
  protected readonly hasErrors = computed(() => this.outcome().hasErrors ?? false);

  protected save(): void {
    this.outcome.set(this.trySave());
  }

  private trySave(): SaveOutcome {
    const { template, labels } = this.form();
    const wrongFields = this.page().listErrors();
    if (wrongFields.length > 0) {
      const details = wrongFields.map((path) => nameField(labels, path));
      return { hasErrors: true, refusal: { message: 'Not saved. Correct these first:', details } };
    }
    const document = this.page().toDocument();
    const checked = checkDocument(template, document);
    return checked.ok
      ? this.saveText(writeDocument(document), `${toFileName(checked.title)}.json`)
      : {
          refusal: { message: 'Not saved. Correct these first:', details: describeProblems(labels, checked.problems) },
        };
  }

  private saveText(text: string, fileName: string): SaveOutcome {
    if (text.length > maxFileLength) {
      return { refusal: { message: 'Not saved. The document is too long to be loaded again.', details: [] } };
    }
    downloadFile(new Blob([text], { type: 'application/json' }), fileName);
    this.saved.emit(text);
    return { fileName };
  }
}
