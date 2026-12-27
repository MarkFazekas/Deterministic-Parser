import { OPS } from 'pdfjs-dist/legacy/build/pdf.mjs';

import type { Pixels } from './fingerprint.ts';
import type { GraphicsStack, GraphicsState } from './graphics-state.ts';
import { identity, type Matrix } from './matrix.ts';
import type { PageContent } from './page-content.ts';
import { type FontGlyph, type PageObjects, PageReader, type Path } from './page-reader.ts';

/** The instructions of a page as PDF.js lists them. */
export interface Instructions {
  readonly fnArray: readonly number[];
  readonly argsArray: readonly unknown[];
}

/** The visible part of a page, and how to get there from PDF coordinates. */
export interface PageView {
  readonly width: number;
  readonly height: number;
  readonly matrix: Matrix;
}

type ReadSetting = (setting: unknown) => Partial<GraphicsState>;
type Instruction = (reader: PageReader, args: readonly unknown[]) => void;

const restore: Instruction = ({ stack }) => {
  stack.restore();
};

const paintImage: Instruction = (reader, [id]) => {
  reader.addImage(reader.objects.image(String(id)));
};

/** A mask has no colours of its own. */
const paintMask: Instruction = (reader) => {
  reader.addImage(null);
};

/** Everything that changes a number or a colour of the state. */
const settings: ReadonlyMap<number, ReadSetting> = new Map<number, ReadSetting>([
  [OPS.setLineWidth, (width) => ({ lineWidth: Number(width) })],
  [OPS.setFillRGBColor, (color) => ({ fill: String(color) })],
  [OPS.setStrokeRGBColor, (color) => ({ stroke: String(color) })],
  [OPS.setFillColorN, () => ({ fill: 'pattern' })],
  [OPS.setStrokeColorN, () => ({ stroke: 'pattern' })],
  [OPS.setLeading, (leading) => ({ leading: Number(leading) })],
  [OPS.setCharSpacing, (spacing) => ({ charSpacing: Number(spacing) })],
  [OPS.setWordSpacing, (spacing) => ({ wordSpacing: Number(spacing) })],
  [OPS.setHScale, (percent) => ({ horizontalScale: Number(percent) / 100 })],
  [OPS.setTextRise, (rise) => ({ rise: Number(rise) })],
  [OPS.setTextRenderingMode, (mode) => ({ renderingMode: Number(mode) })],
]);

const instructions: ReadonlyMap<number, Instruction> = new Map<number, Instruction>([
  [
    OPS.save,
    ({ stack }) => {
      stack.save();
    },
  ],
  [OPS.restore, restore],
  [OPS.endGroup, restore],
  [OPS.paintFormXObjectEnd, restore],
  [OPS.endAnnotation, restore],
  [
    OPS.transform,
    ({ stack }, matrix) => {
      stack.transform(toMatrix(matrix));
    },
  ],
  [
    OPS.paintFormXObjectBegin,
    ({ stack }, [matrix]) => {
      saveAndTransform(stack, matrix);
    },
  ],
  [
    OPS.beginGroup,
    ({ stack }, [group]) => {
      saveAndTransform(stack, (group as { matrix: unknown }).matrix);
    },
  ],
  [
    OPS.beginAnnotation,
    ({ stack }, args) => {
      saveAndTransform(stack, args[2]);
      stack.transform(toMatrix(args[3]));
    },
  ],
  [
    OPS.setGState,
    ({ stack }, [changes]) => {
      applyChanges(stack, changes as [string, unknown][]);
    },
  ],
  [
    OPS.beginText,
    ({ stack }) => {
      stack.setTextMatrix(identity);
    },
  ],
  [
    OPS.setTextMatrix,
    ({ stack }, [matrix]) => {
      stack.setTextMatrix(toMatrix(matrix));
    },
  ],
  [
    OPS.moveText,
    ({ stack }, [x, y]) => {
      stack.moveLine(Number(x), Number(y));
    },
  ],
  [
    OPS.setLeadingMoveText,
    ({ stack }, [x, y]) => {
      stack.state.leading = -Number(y);
      stack.moveLine(Number(x), Number(y));
    },
  ],
  [
    OPS.nextLine,
    ({ stack }) => {
      stack.moveLine(0, -stack.state.leading);
    },
  ],
  [
    OPS.setFont,
    ({ stack }, font) => {
      setFont(stack, font);
    },
  ],
  [
    OPS.showText,
    (reader, [items]) => {
      reader.showText(items as (FontGlyph | number)[]);
    },
  ],
  [
    OPS.constructPath,
    (reader, path) => {
      reader.addPath(path as unknown as Path);
    },
  ],
  [OPS.paintImageXObject, paintImage],
  [OPS.paintSolidColorImageMask, paintMask],
  [
    OPS.paintInlineImageXObject,
    (reader, [image]) => {
      reader.addImage(image as Pixels);
    },
  ],
  [OPS.paintImageMaskXObject, paintMask],
]);

/** Reads everything that the instructions of a page draw. Instructions that do not matter here are skipped. */
export function readInstructions(list: Instructions, view: PageView, objects: PageObjects): PageContent {
  const reader = new PageReader(view.matrix, objects);
  for (const [index, code] of list.fnArray.entries()) {
    const args = (list.argsArray[index] ?? []) as readonly unknown[];
    Object.assign(reader.stack.state, settings.get(code)?.(args[0]));
    instructions.get(code)?.(reader, args);
  }
  const { glyphs, shapes, images } = reader;
  return { width: view.width, height: view.height, glyphs, shapes, images };
}

function setFont({ state }: GraphicsStack, [id, size]: readonly unknown[]): void {
  state.fontId = String(id);
  state.fontSize = Number(size);
}

function applyChanges(stack: GraphicsStack, changes: readonly [string, unknown][]): void {
  for (const [name, setting] of changes) {
    if (name === 'LW') {
      stack.state.lineWidth = Number(setting);
    } else if (name === 'Font') {
      setFont(stack, setting as unknown[]);
    }
  }
}

function saveAndTransform(stack: GraphicsStack, matrix: unknown): void {
  stack.save();
  stack.transform(toMatrix(matrix));
}

/** PDF.js writes a matrix as an array or a typed array, and leaves out one that changes nothing. */
function toMatrix(numbers: unknown): Matrix {
  return numbers === null || numbers === undefined
    ? identity
    : (Array.from(numbers as ArrayLike<number>) as unknown as Matrix);
}
