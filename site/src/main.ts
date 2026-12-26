// SPDX-License-Identifier: MIT
//
// The shell and the router. Routing is by hash, so a reader can link to a page of
// the paper and the back button works, with no server behind the site.

import { append, clear, el } from './dom.ts';
import { loadPaperFile, loadPaperIndex } from './paper.ts';
import { renderDocument, renderHome, renderQuestions, renderRevisions, renderTabs, type Tab } from './repo.ts';

function show(node: HTMLElement): void {
  const root = document.getElementById('app');
  if (!root) return;
  clear(root);
  root.appendChild(node);
}

function message(text: string, remedy: string): HTMLElement {
  const root = el('div', { class: 'blocker' }, el('p', {}, text));
  append(root, [el('p', { class: 'remedy' }, remedy)]);
  return root;
}

type Route =
  | { view: 'home' | 'revisions' | 'questions' }
  | { view: 'file'; path: string; anchor: string | null; source: boolean };

/** Reads the address. One this site does not know, an old fund page say, opens the front page. */
function route(): Route {
  const raw = location.hash.replace(/^#\/?/, '');
  if (raw === 'revisions' || raw === 'questions') return { view: raw };
  const m = /^(paper|source)\/([^~]+)(?:~(.+))?$/.exec(raw);
  return m ? { view: 'file', path: m[2]!, anchor: m[3] ? decodeURIComponent(m[3]) : null, source: m[1] === 'source' } : { view: 'home' };
}

async function showTabs(active: Tab): Promise<void> {
  const nav = document.getElementById('nav');
  if (!nav) return;
  const index = await loadPaperIndex().catch(() => null);
  clear(nav);
  nav.appendChild(renderTabs(active, index?.questions.length ?? null));
}

async function renderRoute(at: Route): Promise<void> {
  try {
    const index = await loadPaperIndex();
    if (at.view === 'revisions') show(renderRevisions(index));
    else if (at.view === 'questions') show(renderQuestions(index));
    else {
      const wanted = at.view === 'file' ? at : null;
      const path = wanted ? wanted.path : 'README.md';
      const file = index.files.find((f) => f.path === path);
      if (!file) {
        show(message(`There is no file called ${path} in the paper.`, 'Open the Paper tab for the list of files.'));
        return;
      }
      const text = await loadPaperFile(file);
      if (!wanted) show(renderHome(index, text));
      else {
        show(renderDocument({ index, file, text, source: wanted.source }));
        const target = wanted.anchor ? document.getElementById(wanted.anchor) : null;
        if (target) {
          target.scrollIntoView();
          return;
        }
      }
    }
    window.scrollTo(0, 0);
  } catch (e) {
    show(message((e as Error).message, 'Try reloading the page.'));
  }
}

function render(): void {
  const at = route();
  void showTabs(at.view === 'revisions' || at.view === 'questions' ? at.view : 'paper');
  void renderRoute(at);
}

window.addEventListener('hashchange', render);
render();
