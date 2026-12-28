import { identity, type Matrix, multiply } from './matrix.ts';

/** What `save` and `restore` of a PDF cover, as far as we measure it. */
export interface GraphicsState {
  /** From user space to points from the top left corner of the page. */
  matrix: Matrix;
  fill: string;
  stroke: string;
  lineWidth: number;
  fontId: string;
  fontSize: number;
  charSpacing: number;
  wordSpacing: number;
  horizontalScale: number;
  leading: number;
  rise: number;
  renderingMode: number;
}

/** Follows the drawing instructions of a page. */
export class GraphicsStack {
  state: GraphicsState;
  textMatrix: Matrix = identity;
  private lineMatrix: Matrix = identity;
  private readonly saved: GraphicsState[] = [];

  /** Starts with the state that every page has, and the way from PDF coordinates to the page. */
  constructor(matrix: Matrix) {
    this.state = {
      matrix,
      fill: '#000000',
      stroke: '#000000',
      lineWidth: 1,
      fontId: '',
      fontSize: 0,
      charSpacing: 0,
      wordSpacing: 0,
      horizontalScale: 1,
      leading: 0,
      rise: 0,
      renderingMode: 0,
    };
  }

  /** Keeps a copy of the state. */
  save(): void {
    this.saved.push({ ...this.state });
  }

  /** Goes back to the last copy; damaged files restore more often than they save. */
  restore(): void {
    this.state = this.saved.pop() ?? this.state;
  }

  /** Changes the coordinate system. */
  transform(matrix: Matrix): void {
    this.state.matrix = multiply(this.state.matrix, matrix);
  }

  /** Places the start of a line of text. */
  setTextMatrix(matrix: Matrix): void {
    this.lineMatrix = matrix;
    this.textMatrix = matrix;
  }

  /** Starts a new line of text relative to the last one. */
  moveLine(x: number, y: number): void {
    this.setTextMatrix(multiply(this.lineMatrix, [1, 0, 0, 1, x, y]));
  }

  /** Moves right within the line, by a distance in text space. */
  advance(distance: number): void {
    this.textMatrix = multiply(this.textMatrix, [1, 0, 0, 1, distance, 0]);
  }
}
