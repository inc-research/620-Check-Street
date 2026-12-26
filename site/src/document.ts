// SPDX-License-Identifier: MIT
//
// Draws one document from paper/: Markdown, a data table, or a figure.

import { append, el } from './dom.ts';
import { parseCsv, parseMarkdown, plainText, resolvePath, type Block, type Inline } from './markdown.ts';

/** The address of a file in the paper, and optionally a heading inside it. */
export function paperHref(path: string, anchor?: string | null): string {
  return `#/paper/${path}${anchor ? `~${anchor}` : ''}`;
}

function link(href: string, from: string, children: Inline[]): HTMLElement {
  const inside = resolvePath(from, href);
  if (inside) return el('a', { href: paperHref(inside.path, inside.anchor) }, ...inlines(children, from));
  // Only web links leave the paper. Anything else is shown as its words.
  if (!/^https:\/\//.test(href)) return el('span', {}, ...inlines(children, from));
  const a = el('a', { href, class: 'out' }, ...inlines(children, from));
  // The site a reader follows a source to is not told where they came from.
  a.setAttribute('rel', 'noopener noreferrer');
  return a;
}

function inlines(nodes: Inline[], from: string): (Node | string)[] {
  return nodes.map((n) => {
    switch (n.kind) {
      case 'text': return n.text;
      case 'code': return el('code', {}, n.text);
      case 'strong': return el('strong', {}, ...inlines(n.children, from));
      case 'em': return el('em', {}, ...inlines(n.children, from));
      case 'link': return link(n.href, from, n.children);
    }
  });
}

const HEADINGS = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6'] as const;

function image(src: string, alt: string, from: string): HTMLElement {
  const target = resolvePath(from, src);
  const img = el('img', {});
  img.setAttribute('src', `./paper/${target?.path ?? src}`);
  img.setAttribute('alt', alt);
  img.setAttribute('loading', 'lazy');
  return el('figure', {}, img);
}

function block(b: Block, from: string): HTMLElement {
  switch (b.kind) {
    case 'heading': return el(HEADINGS[b.level - 1]!, { id: b.id }, ...inlines(b.children, from));
    case 'paragraph': return el('p', {}, ...inlines(b.children, from));
    case 'image': return image(b.src, b.alt, from);
    case 'rule': return el('hr', {});
    case 'code': return el('pre', {}, el('code', {}, b.text));
    case 'list':
      return el(b.ordered ? 'ol' : 'ul', {}, ...b.items.map((i) => el('li', {}, ...inlines(i, from))));
    case 'quote':
      return el(
        'blockquote',
        { class: b.callout ? `callout ${b.callout}` : undefined },
        b.callout ? el('p', { class: 'callout-name' }, b.callout) : null,
        ...b.blocks.map((x) => block(x, from)),
      );
    case 'table':
      return el('div', { class: 'scroll-x' }, el(
        'table', {},
        el('thead', {}, el('tr', {}, ...b.head.map((c, i) => el('th', { scope: 'col', class: b.align[i] }, ...inlines(c, from))))),
        el('tbody', {}, ...b.rows.map((r) => el('tr', {}, ...r.map((c, i) => el('td', { class: b.align[i] }, ...inlines(c, from)))))),
      ));
  }
}

export function renderMarkdown(source: string, path: string): HTMLElement {
  return el('article', { class: 'prose' }, ...parseMarkdown(source).map((b) => block(b, path)));
}

/** The second-level headings, for the outline beside a long document. */
export function outline(source: string): { id: string; text: string }[] {
  return parseMarkdown(source).flatMap((b) =>
    b.kind === 'heading' && b.level === 2 ? [{ id: b.id, text: plainText(b.children) }] : []);
}

export function renderSource(source: string): HTMLElement {
  const lines = source.replace(/\n$/, '').split('\n');
  return el('table', { class: 'source' }, el('tbody', {}, ...lines.map((l, i) =>
    el('tr', {}, el('td', { class: 'line-no', 'aria-hidden': 'true' }, String(i + 1)), el('td', { class: 'line' }, l || ' ')))));
}

const SHOWN_ROWS = 200;

export function renderCsv(source: string): HTMLElement {
  const [head = [], ...rows] = parseCsv(source);
  const numeric = head.map((_, i) => rows.length > 0 && rows.every((r) => !r[i] || !Number.isNaN(Number(r[i]))));
  const root = el('div', {});
  append(root, [
    el('p', { class: 'caption pad' }, rows.length > SHOWN_ROWS
      ? `The first ${SHOWN_ROWS} of ${rows.length} rows. Download the file for the rest.`
      : `${rows.length} rows.`),
    el('div', { class: 'scroll-x' }, el(
      'table', { class: 'csv' },
      el('thead', {}, el('tr', {}, ...head.map((h, i) => el('th', { scope: 'col', class: numeric[i] ? 'right' : undefined }, h.replaceAll('_', ' '))))),
      el('tbody', {}, ...rows.slice(0, SHOWN_ROWS).map((r) =>
        el('tr', {}, ...head.map((_, i) => el('td', { class: numeric[i] ? 'right' : undefined }, r[i] ?? ''))))),
    )),
  ]);
  return root;
}
