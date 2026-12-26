// SPDX-License-Identifier: MIT
import { deepStrictEqual, strictEqual } from 'node:assert/strict';
import { test } from 'node:test';
import { parseCsv, parseInline, parseMarkdown, plainText, resolvePath, slug } from '../src/paper/markdown.ts';

test('blocks are read in order', () => {
  const md = '<!-- note -->\n# Title\n\nOne\ntwo.\n\n- a\n  more\n- b\n\n1. x\n\n---\n\n```sh\nls | wc\n```\n\n![Alt](f.svg)\n';
  deepStrictEqual(parseMarkdown(md).map((b) => b.kind), ['heading', 'paragraph', 'list', 'list', 'rule', 'code', 'image']);
});

test('a table keeps its alignment', () => {
  const [t] = parseMarkdown('| A | B |\n|---|---:|\n| **x** | 1 |');
  strictEqual(t!.kind, 'table');
  if (t!.kind !== 'table') return;
  deepStrictEqual(t!.align, ['left', 'right']);
  strictEqual(plainText(t!.rows[0]![0]!), 'x');
});

test('a callout is named and holds its own blocks', () => {
  const [q] = parseMarkdown('> [!IMPORTANT]\n> Read this.');
  deepStrictEqual(q, { kind: 'quote', callout: 'important', blocks: [{ kind: 'paragraph', children: [{ kind: 'text', text: 'Read this.' }] }] });
});

test('markup in a document stays text', () => {
  deepStrictEqual(parseInline('<img src=x>'), [{ kind: 'text', text: '<img src=x>' }]);
});

test('headings repeat without sharing an anchor', () => {
  const ids = parseMarkdown('## Data\n\n## Data').map((b) => (b.kind === 'heading' ? b.id : ''));
  deepStrictEqual(ids, ['data', 'data-1']);
  strictEqual(slug('What’s next, then?'), 'whats-next-then');
});

test('links resolve inside the paper and nowhere else', () => {
  deepStrictEqual(resolvePath('appendix/a.md', '../2-x.md#top'), { path: '2-x.md', anchor: 'top' });
  strictEqual(resolvePath('a.md', 'https://example.com'), null);
  strictEqual(resolvePath('a.md', 'javascript:alert(1)'), null);
  strictEqual(resolvePath('a.md', '../data/x'), null);
});

test('quoted commas do not split a field', () => {
  deepStrictEqual(parseCsv('a,b\n"x, y",2'), [['a', 'b'], ['x, y', '2']]);
});
