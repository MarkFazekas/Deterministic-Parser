/** How the one kind of message of V8 starts that quotes the file and does not name the position. */
const quotingStart = 'Unexpected token ';

/** Parses JSON. Fails with a message that has the position of the mistake but no text of the file, which is private. */
export function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch (error) {
    const { message } = error as SyntaxError;
    throw new SyntaxError(message.startsWith(quotingStart) ? describeUnexpectedCharacter(text) : message, {
      cause: error,
    });
  }
}

function hasUnexpectedToken(text: string): boolean {
  try {
    JSON.parse(text);
    return false;
  } catch (error) {
    return (error as SyntaxError).message.startsWith(quotingStart);
  }
}

function describeUnexpectedCharacter(text: string): string {
  // The start of the text has the same problem exactly if it includes the character, so halving the range finds it.
  let [valid, broken] = [0, text.length];
  while (broken - valid > 1) {
    const middle = Math.floor((valid + broken) / 2);
    if (hasUnexpectedToken(text.slice(0, middle))) {
      broken = middle;
    } else {
      valid = middle;
    }
  }
  const lines = text.slice(0, valid).split('\n');
  const place = `line ${String(lines.length)} column ${String((lines.at(-1)?.length ?? 0) + 1)}`;
  return `Unexpected character in JSON at position ${String(valid)} (${place})`;
}
