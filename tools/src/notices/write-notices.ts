import { writeFileSync } from 'node:fs';
import path from 'node:path';

import { writePage } from './page.ts';
import { checkProducts, listProducts, readProducts } from './products.ts';

const root = path.join(import.meta.dirname, '../../..');
const products = readProducts(root);

process.stdout.write(listProducts(products));
for (const problem of checkProducts(products)) {
  process.stderr.write(`${problem}\n`);
  process.exitCode = 1;
}
writeFileSync(path.join(root, 'dist/notices/notices.html'), writePage(products));
