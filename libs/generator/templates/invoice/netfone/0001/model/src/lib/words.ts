import Big from 'big.js';

const small = [
  ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'],
  ['thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'],
].flat();
const tens = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
/** What stands behind each group of three digits, from the last one. A calculated total has at most 24 digits. */
const scales = ['', 'thousand', 'million', 'billion', 'trillion', 'quadrillion', 'quintillion', 'sextillion'];

/** Writes a rounded amount in words, with its decimals as a fraction: `minus twelve thousand and 50/100`. */
export function writeInWords(amount: Big, decimals: number): string {
  const size = amount.abs();
  const words = writeWhole(size.toFixed(0, Big.roundDown));
  const fraction = decimals === 0 ? '' : ` and ${size.toFixed(decimals).slice(-decimals)}/1${'0'.repeat(decimals)}`;
  return `${amount.lt(0) ? 'minus ' : ''}${words}${fraction}`;
}

function writeWhole(digits: string): string {
  const count = Math.ceil(digits.length / 3);
  const padded = digits.padStart(count * 3, '0');
  const words = Array.from({ length: count }, (_, index) => {
    const value = new Big(padded.slice(index * 3, index * 3 + 3)).toNumber();
    return value === 0 ? [] : [writeGroup(value), scales[count - 1 - index]];
  });
  return words.flat().join(' ').trim() || 'zero';
}

/** Writes a number from 1 to 999. */
function writeGroup(value: number): string {
  const rest = value % 100;
  if (value === rest) {
    return writeSmall(rest);
  }
  const hundreds = `${writeSmall((value - rest) / 100)} hundred`;
  return rest === 0 ? hundreds : `${hundreds} ${writeSmall(rest)}`;
}

/** Writes a number from 1 to 99. */
function writeSmall(value: number): string {
  const one = value % 10;
  const ten = tens[(value - one) / 10];
  return small[value] ?? (one === 0 ? [ten] : [ten, small[one]]).join('-');
}
