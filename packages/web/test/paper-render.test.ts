// SPDX-License-Identifier: MIT
//
// The research paper as a reader sees it, built from the committed files (3F D-27).

import { deepStrictEqual, ok, strictEqual } from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { afterEach, test } from 'node:test';

import { installDom } from './dom-shim3f.ts';
import type { FakeElement } from './dom-shim.ts';
import { parseMarkdown } from '../../core/src/paper/markdown.ts';
import type { PaperIndex } from '../src/state.ts';

const paper = join(dirname(fileURLToPath(import.meta.url)), '..', '..', '..', 'paper');
const read = (path: string) => readFileSync(join(paper, path), 'utf8');
const index = JSON.parse(read('index.json')) as PaperIndex;
const documents = index.files.filter((f) => f.kind === 'document');

let installed: { uninstall: () => void } | null = null;
afterEach(() => {
  installed?.uninstall();
  installed = null;
});

async function views() {
  installed = installDom();
  return import('../src/views/paper/repo.ts');
}

test('every listed file is there', () => {
  deepStrictEqual(index.files.filter((f) => !existsSync(join(paper, f.path))), []);
});

test('no place for a number was left unfilled', () => {
  for (const f of documents) ok(!/\{\{|\bNaN\b|undefined/.test(read(f.path)), f.path);
});

test('every document draws, and each link inside the paper goes to a listed file', async () => {
  const { renderDocument } = await views();
  const listed = new Set(index.files.map((f) => f.path));
  for (const f of documents) {
    const node = renderDocument({ index, file: f, text: read(f.path), source: false }) as unknown as FakeElement;
    ok(node.findAll('h1').length >= 1, `${f.path} has no title`);
    for (const a of node.findAll('a')) {
      const href = a.getAttribute('href') ?? '';
      ok(/^(#|https:|paper\/)/.test(href), `${f.path}: ${href}`);
      const to = /^#\/(?:paper|source)\/([^~]+)/.exec(href)?.[1];
      if (to) ok(listed.has(to), `${f.path} links to ${to}`);
      if (href.startsWith('https:')) strictEqual(a.getAttribute('rel'), 'noopener noreferrer');
    }
    for (const img of node.findAll('img')) {
      ok(existsSync(join(paper, img.getAttribute('src')!.replace('./paper/', ''))), `${f.path}: ${img.getAttribute('src')}`);
      ok((img.getAttribute('alt') ?? '').length > 20, `${f.path}: a figure without a description`);
    }
  }
});

test('headings in a document have different anchors', () => {
  for (const f of documents) {
    const anchors = parseMarkdown(read(f.path)).flatMap((b) => (b.kind === 'heading' ? [b.id] : []));
    strictEqual(new Set(anchors).size, anchors.length, f.path);
  }
});

test('the front page lists every root file and draws the README', async () => {
  const { renderHome } = await views();
  const text = (renderHome(index, read('README.md')) as unknown as FakeElement).textContent;
  for (const f of index.files.filter((x) => !x.path.includes('/'))) ok(text.includes(f.path), f.path);
  ok(text.includes('What is the buffer worth?'));
});
