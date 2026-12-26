// SPDX-License-Identifier: MIT
//
// The site in the shape of a repository whose files are documents (3F D-27).
//
// The front page is a file list with the README under it. A document opens with
// the file tree beside it. Revisions and open questions sit where a repository
// keeps its commits and issues.

import { append, el } from '../../shim.ts';
import type { PaperFile, PaperIndex } from '../../state.ts';
import { outline, paperHref, renderCsv, renderMarkdown, renderSource } from './document.ts';

export type Tab = 'paper' | 'funds' | 'revisions' | 'questions';

export function renderTabs(active: Tab, questions: number | null): HTMLElement {
  const tab = (id: Tab, href: string, label: string, count?: number | null) =>
    el('a', { href, class: `tab tab-${id}`, 'aria-current': id === active ? 'page' : undefined },
      label, count ? el('span', { class: 'count' }, String(count)) : null);
  return el('div', { class: 'tabs' },
    tab('paper', '#/', 'Paper'),
    tab('funds', '#/funds', 'Fund reports'),
    tab('questions', '#/questions', 'Open questions', questions),
    tab('revisions', '#/revisions', 'Revisions'));
}

const KIND: Record<PaperFile['kind'], string> = { document: '¶', data: '▦', figure: '◔' };

function icon(kind: PaperFile['kind'] | 'folder'): HTMLElement {
  return el('span', { class: `icon icon-${kind}`, 'aria-hidden': 'true' }, kind === 'folder' ? '▸' : KIND[kind]);
}

const folderOf = (f: PaperFile) => (f.path.includes('/') ? f.path.split('/')[0]! : null);
const nameOf = (f: PaperFile) => f.path.split('/').at(-1)!;

function folders(index: PaperIndex): string[] {
  return [...new Set(index.files.map(folderOf).filter((f): f is string => f !== null))];
}

function row(f: PaperFile): HTMLElement {
  return el('li', { class: 'file-row' },
    el('span', { class: 'file-name' }, icon(f.kind), el('a', { href: paperHref(f.path) }, f.title), el('code', {}, nameOf(f))),
    el('span', { class: 'file-about' }, f.summary));
}

export function renderHome(index: PaperIndex, readme: string): HTMLElement {
  const latest = index.revisions[0]!;
  const root = el('section', { class: 'repo-home' });
  const main = el('div', { class: 'repo-main' });
  append(main, [
    el('div', { class: 'box' },
      el('div', { class: 'box-head' },
        el('strong', {}, `Revision ${latest.version}`), ` ${latest.title}`,
        el('a', { href: '#/revisions', class: 'push' }, `${index.revisions.length} ${index.revisions.length === 1 ? 'revision' : 'revisions'} · ${latest.date}`)),
      el('ul', { class: 'files' },
        ...index.files.filter((f) => folderOf(f) === null && f.path !== 'README.md').map(row)),
      ...folders(index).map((name) => {
        const inside = index.files.filter((f) => folderOf(f) === name);
        return el('details', { class: 'folder' },
          el('summary', {}, icon('folder'), name, el('span', { class: 'count' }, String(inside.length))),
          el('ul', { class: 'files' }, ...inside.map(row)));
      })),
    el('div', { class: 'box' },
      el('div', { class: 'box-head' }, el('strong', {}, 'README.md')),
      renderMarkdown(readme, 'README.md')),
  ]);
  append(root, [
    main,
    el('aside', { class: 'about' },
      el('h2', {}, 'About'),
      el('p', {}, index.about),
      el('p', { class: 'topics' }, ...index.topics.map((t) => el('span', { class: 'topic' }, t))),
      el('dl', {}, ...index.facts.flatMap((f) => [el('dt', {}, f.label), el('dd', {}, f.value)]))),
  ]);
  return root;
}

function tree(index: PaperIndex, current: string): HTMLElement {
  const item = (f: PaperFile) =>
    el('li', {}, el('a', { href: paperHref(f.path), 'aria-current': f.path === current ? 'page' : undefined }, icon(f.kind), f.title));
  // Closed on a phone, where it would otherwise push the document off the screen.
  const wide = typeof window === 'undefined' || !window.matchMedia || window.matchMedia('(min-width: 60rem)').matches;
  const node = el('details', { class: 'tree' },
    el('summary', {}, 'Files'),
    el('ul', {}, ...index.files.filter((f) => folderOf(f) === null).map(item)),
    ...folders(index).map((name) => {
      const inside = index.files.filter((f) => folderOf(f) === name);
      const folder = el('details', {}, el('summary', {}, icon('folder'), name), el('ul', {}, ...inside.map(item)));
      if (inside.some((f) => f.path === current)) folder.setAttribute('open', '');
      return folder;
    }));
  if (wide) node.setAttribute('open', '');
  return node;
}

export interface DocumentView {
  index: PaperIndex;
  file: PaperFile;
  text: string;
  source: boolean;
}

export function renderDocument({ index, file, text, source }: DocumentView): HTMLElement {
  const docs = index.files.filter((f) => f.kind === 'document');
  const at = docs.findIndex((f) => f.path === file.path);
  const [before, after] = at < 0 ? [undefined, undefined] : [docs[at - 1], docs[at + 1]];
  const heads = file.kind === 'document' && !source ? outline(text) : [];

  let body: HTMLElement;
  if (file.kind === 'figure') {
    const img = el('img', {});
    img.setAttribute('src', `./paper/${file.path}`);
    img.setAttribute('alt', file.summary);
    body = el('figure', { class: 'pad' }, img);
  } else if (source) body = el('div', { class: 'scroll-x' }, renderSource(text));
  else body = file.kind === 'data' ? renderCsv(text) : renderMarkdown(text, file.path);

  const view = (href: string, label: string, on: boolean) =>
    el('a', { href, class: 'seg', 'aria-current': on ? 'true' : undefined }, label);
  const parts = file.path.split('/');

  return el('section', { class: 'repo-doc' },
    tree(index, file.path),
    el('div', { class: 'repo-main' },
      el('p', { class: 'crumbs' }, el('a', { href: '#/' }, 'paper'), ...parts.flatMap((p, i) => [' / ', i === parts.length - 1 ? el('strong', {}, p) : p])),
      heads.length > 2
        ? el('details', { class: 'outline' }, el('summary', {}, 'On this page'),
          el('ul', {}, ...heads.map((h) => el('li', {}, el('a', { href: paperHref(file.path, h.id) }, h.text)))))
        : null,
      el('div', { class: 'box' },
        el('div', { class: 'box-head' },
          file.kind === 'figure' ? el('strong', {}, file.title) : el('span', { class: 'segments' },
            view(paperHref(file.path), file.kind === 'data' ? 'Table' : 'Read', !source),
            view(`#/source/${file.path}`, 'Source', source)),
          el('span', { class: 'quiet' }, file.size),
          el('a', { href: `paper/${file.path}`, download: parts.at(-1)!, class: 'push' }, 'Download')),
        body),
      el('div', { class: 'pager' },
        before ? el('a', { href: paperHref(before.path) }, `← ${before.title}`) : el('span', {}),
        after ? el('a', { href: paperHref(after.path) }, `${after.title} →`) : null)));
}

export function renderRevisions(index: PaperIndex): HTMLElement {
  return el('section', {},
    el('h2', {}, 'Revisions'),
    el('p', { class: 'caption' }, 'What changed in the paper, and why. The newest is first.'),
    el('ol', { class: 'timeline' }, ...index.revisions.map((r) =>
      el('li', {},
        el('div', { class: 'box' },
          el('div', { class: 'box-head' }, el('code', {}, r.version), el('strong', {}, r.title), el('span', { class: 'push' }, r.date)),
          el('ul', { class: 'pad' }, ...r.changes.map((c) => el('li', {}, c))))))));
}

export function renderQuestions(index: PaperIndex): HTMLElement {
  return el('section', {},
    el('h2', {}, 'Open questions'),
    el('p', { class: 'caption' }, 'What the paper does not settle, and what would settle it.'),
    el('div', { class: 'box' }, ...index.questions.map((q, i) =>
      el('details', { class: 'question' },
        el('summary', {}, el('span', { class: 'open-dot', 'aria-hidden': 'true' }), q.title,
          el('span', { class: `topic label-${q.label}` }, q.label), el('span', { class: 'quiet push' }, `#${i + 1}`)),
        el('p', {}, q.body),
        el('p', {}, el('strong', {}, 'What would settle it: '), q.settles)))));
}
