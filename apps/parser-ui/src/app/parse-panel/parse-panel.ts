import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { MatButton } from '@angular/material/button';

import { downloadFile } from '../download-file';
import { describeResult } from '../parser-server/parse-result';
import { ParserServer } from '../parser-server/parser-server';

/** What the page says about the PDF that was chosen last. */
interface Report {
  /** The name of the file, if it is about one. */
  readonly fileName?: string;
  readonly title: string;
  readonly explanation: string;
  readonly isProblem: boolean;
  /** The names of the schemas, with their versions. */
  readonly schemas: readonly string[];
  /** The exact answer of the server. */
  readonly json?: string;
}

/** Takes a PDF, has it parsed by the server and offers the answer as a file. */
@Component({
  selector: 'parser-parse-panel',
  imports: [MatButton],
  templateUrl: './parse-panel.html',
  styleUrl: './parse-panel.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  // A file that misses a drop area would replace this page, so the whole page is one.
  host: {
    '(document:dragover)': 'allowDrop($event)',
    '(document:dragleave)': 'isDragging.set(false)',
    '(document:drop)': 'drop($event)',
  },
})
export class ParsePanel {
  protected readonly server = inject(ParserServer);

  protected readonly isDragging = signal(false);
  protected readonly report = signal<Report | undefined>(undefined);
  /** Whether several files were refused while the PDF of the report was read. */
  protected readonly hasRefusedFiles = signal(false);

  /** What the page says while a PDF is read, or nothing. */
  private progress: Report | undefined;

  protected choose(picker: HTMLInputElement): void {
    const files = [...(picker.files ?? [])];
    // Otherwise the browser would not report the same file again.
    picker.value = '';
    this.take(files);
  }

  protected allowDrop(event: DragEvent): void {
    if (!event.dataTransfer?.types.includes('Files')) {
      return;
    }
    event.preventDefault();
    this.isDragging.set(true);
  }

  protected drop(event: DragEvent): void {
    this.isDragging.set(false);
    const files = [...(event.dataTransfer?.files ?? [])];
    if (files.length === 0) {
      return;
    }
    event.preventDefault();
    this.take(files);
  }

  protected download({ fileName = '', json = '' }: Report): void {
    downloadFile(new Blob([json], { type: 'application/json' }), `${fileName.replace(/\.pdf$/i, '')}.json`);
  }

  private take([file, ...others]: readonly File[]): void {
    if (others.length > 0 && this.progress) {
      // The PDF that is being read goes on, and its answer still needs its place.
      this.hasRefusedFiles.set(true);
    } else if (others.length > 0) {
      this.hasRefusedFiles.set(false);
      this.report.set(createProblem('Choose one PDF at a time. Nothing was sent.'));
    } else if (file) {
      void this.parse(file);
    }
  }

  private async parse(file: File): Promise<void> {
    const progress: Report = {
      fileName: file.name,
      title: 'Reading the PDF…',
      explanation: 'This can take a few minutes while the server is busy with other files.',
      isProblem: false,
      schemas: [],
    };
    this.progress = progress;
    this.hasRefusedFiles.set(false);
    this.report.set(progress);
    const canRead = await isReadable(file);
    // The user may have chosen another file in the meantime, and sending this one would end the upload of that one.
    if (this.progress !== progress) {
      return;
    }
    const report = canRead
      ? await this.makeReport(file)
      : createProblem('The browser cannot read this file. Nothing was sent.');
    // Also while it was read by the server.
    if (this.progress !== progress) {
      return;
    }
    this.progress = undefined;
    this.report.set({ ...report, fileName: file.name });
  }

  private async makeReport(file: File): Promise<Report> {
    const outcome = await this.server.parse(file);
    if (!outcome.ok) {
      return createProblem(outcome.reason);
    }
    return {
      ...describeResult(outcome.answer),
      isProblem: outcome.answer.status !== 'complete',
      json: outcome.json,
    };
  }
}

function createProblem(explanation: string): Report {
  return { title: 'Not parsed', explanation, isProblem: true, schemas: [] };
}

/** A folder can be dropped too, and a file can disappear; without this, both would look like a lost connection. */
async function isReadable(file: File): Promise<boolean> {
  try {
    await file.slice(0, 1).arrayBuffer();
    return true;
  } catch {
    return false;
  }
}
