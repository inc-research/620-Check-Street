// SPDX-License-Identifier: MIT
//
// A small Markdown reader for the paper (3F D-27).
//
// The documents in paper/ are read on GitHub and on the site, from one file. So
// this covers the part of GitHub's Markdown those documents use and nothing
// else: headings, paragraphs, lists one level deep, tables, quotes and GitHub's
// callouts, code fences, rules, images, links, bold, italic and inline code.
//
// It returns data, never markup. The page builds elements from it with
// textContent, so a document cannot put HTML on the page.

export type Inline =
  | { kind: 'text'; text: string }
  | { kind: 'code'; text: string }
  | { kind: 'strong' | 'em'; children: Inline[] }
  | { kind: 'link'; href: string; children: Inline[] };

export type Align = 'left' | 'right' | 'center';

export type Block =
  | { kind: 'heading'; level: number; id: string; children: Inline[] }
  | { kind: 'paragraph'; children: Inline[] }
  | { kind: 'image'; src: string; alt: string }
  | { kind: 'list'; ordered: boolean; items: Inline[][] }
  | { kind: 'table'; align: Align[]; head: Inline[][]; rows: Inline[][][] }
  | { kind: 'code'; lang: string; text: string }
  | { kind: 'quote'; callout: string | null; blocks: Block[] }
  | { kind: 'rule' };

const INLINE = /`([^`]+)`|\*\*(.+?)\*\*|\*(.+?)\*|\[([^\]]+)\]\(([^)\s]+)\)/;

export function parseInline(text: string): Inline[] {
  const out: Inline[] = [];
  let rest = text;
  while (rest) {
    const m = INLINE.exec(rest);
    if (!m) break;
    if (m.index > 0) out.push({ kind: 'text', text: rest.slice(0, m.index) });
    if (m[1] !== undefined) out.push({ kind: 'code', text: m[1] });
    else if (m[2] !== undefined) out.push({ kind: 'strong', children: parseInline(m[2]) });
    else if (m[3] !== undefined) out.push({ kind: 'em', children: parseInline(m[3]) });
    else out.push({ kind: 'link', href: m[5]!, children: parseInline(m[4]!) });
    rest = rest.slice(m.index + m[0].length);
  }
  if (rest) out.push({ kind: 'text', text: rest });
  return out;
}

export function plainText(nodes: Inline[]): string {
  return nodes.map((n) => ('text' in n ? n.text : plainText(n.children))).join('');
}

/** GitHub's own rule for heading anchors, so one link works in both places. */
export function slug(text: string): string {
  return text.toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu, '').trim().replace(/\s/g, '-');
}

const cells = (line: string): string[] =>
  line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());

const HEADING = /^(#{1,6})\s+(.*)$/;
const BULLET = /^[-*]\s+(.*)$/;
const NUMBER = /^\d+\.\s+(.*)$/;
const DIVIDER = /^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;
const IMAGE = /^!\[([^\]]*)\]\(([^)\s]+)\)$/;

function startsBlock(line: string): boolean {
  return (
    HEADING.test(line) || BULLET.test(line) || NUMBER.test(line) || IMAGE.test(line) ||
    line.startsWith('```') || line.startsWith('>') || line.startsWith('|') || line === '---'
  );
}

export function parseMarkdown(source: string): Block[] {
  // Comments carry the "generated, do not edit" notice, which GitHub hides too.
  const lines = source.replace(/<!--[\s\S]*?-->/g, '').split(/\r?\n/).map((l) => l.trimEnd());
  const blocks: Block[] = [];
  const seen = new Map<string, number>();
  let i = 0;

  while (i < lines.length) {
    const line = lines[i]!;
    if (!line.trim()) {
      i += 1;
      continue;
    }

    if (line.startsWith('```')) {
      const lang = line.slice(3).trim();
      const body: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i]!.startsWith('```')) body.push(lines[i++]!);
      i += 1;
      blocks.push({ kind: 'code', lang, text: body.join('\n') });
      continue;
    }

    const heading = HEADING.exec(line);
    if (heading) {
      const children = parseInline(heading[2]!);
      const base = slug(plainText(children));
      const n = seen.get(base) ?? 0;
      seen.set(base, n + 1);
      blocks.push({ kind: 'heading', level: heading[1]!.length, id: n ? `${base}-${n}` : base, children });
      i += 1;
      continue;
    }

    if (line === '---') {
      blocks.push({ kind: 'rule' });
      i += 1;
      continue;
    }

    const image = IMAGE.exec(line);
    if (image) {
      blocks.push({ kind: 'image', alt: image[1]!, src: image[2]! });
      i += 1;
      continue;
    }

    if (line.startsWith('>')) {
      const body: string[] = [];
      while (i < lines.length && lines[i]!.startsWith('>')) body.push(lines[i++]!.replace(/^>\s?/, ''));
      const callout = /^\[!(\w+)\]$/.exec(body[0] ?? '');
      if (callout) body.shift();
      blocks.push({ kind: 'quote', callout: callout ? callout[1]!.toLowerCase() : null, blocks: parseMarkdown(body.join('\n')) });
      continue;
    }

    if (line.startsWith('|') && DIVIDER.test(lines[i + 1] ?? '')) {
      const head = cells(line).map(parseInline);
      const align = cells(lines[i + 1]!).map((c): Align =>
        c.endsWith(':') ? (c.startsWith(':') ? 'center' : 'right') : 'left');
      i += 2;
      const rows: Inline[][][] = [];
      while (i < lines.length && lines[i]!.startsWith('|')) rows.push(cells(lines[i++]!).map(parseInline));
      blocks.push({ kind: 'table', align, head, rows });
      continue;
    }

    const marker = BULLET.test(line) ? BULLET : NUMBER.test(line) ? NUMBER : null;
    if (marker) {
      const items: string[] = [];
      while (i < lines.length) {
        const m = marker.exec(lines[i]!);
        if (m) items.push(m[1]!);
        // An indented line carries on the item above it.
        else if (/^\s+\S/.test(lines[i]!)) items[items.length - 1] += ` ${lines[i]!.trim()}`;
        else break;
        i += 1;
      }
      blocks.push({ kind: 'list', ordered: marker === NUMBER, items: items.map(parseInline) });
      continue;
    }

    const words: string[] = [line.trim()];
    i += 1;
    while (i < lines.length && lines[i]!.trim() && !startsBlock(lines[i]!)) words.push(lines[i++]!.trim());
    blocks.push({ kind: 'paragraph', children: parseInline(words.join(' ')) });
  }
  return blocks;
}

/** Comma-separated values with double-quoted fields, for the data files. */
export function parseCsv(source: string): string[][] {
  return source.trim().split(/\r?\n/).map((line) => {
    const row: string[] = [];
    for (const m of line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)) {
      row.push(m[1] !== undefined ? m[1].replaceAll('""', '"') : m[2] ?? '');
    }
    return row;
  });
}

/** A link in one document, as a path from the root of paper/. Null for anything outside it. */
export function resolvePath(from: string, href: string): { path: string; anchor: string | null } | null {
  if (/^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith('/')) return null;
  const [target, anchor] = href.split('#') as [string, string | undefined];
  if (!target) return { path: from, anchor: anchor ?? null };
  const parts = from.split('/').slice(0, -1);
  for (const p of target.split('/')) {
    if (p === '..') {
      if (parts.length === 0) return null;
      parts.pop();
    } else if (p !== '.') parts.push(p);
  }
  return { path: parts.join('/'), anchor: anchor ?? null };
}
