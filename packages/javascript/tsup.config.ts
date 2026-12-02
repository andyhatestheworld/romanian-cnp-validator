import { defineConfig } from 'tsup';

export default defineConfig([
  // npm: ESM + CommonJS with type declarations
  {
    entry: { index: 'src/index.ts' },
    format: ['esm', 'cjs'],
    dts: true,
    clean: true,
    target: 'es2020',
  },
  // CDN: a single minified file that exposes `window.RomanianCNP`
  {
    entry: { cnp: 'src/index.ts' },
    format: ['iife'],
    globalName: 'RomanianCNP',
    minify: true,
    target: 'es2017',
    outExtension: () => ({ js: '.min.js' }),
  },
]);
