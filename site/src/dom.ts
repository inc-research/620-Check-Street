// SPDX-License-Identifier: MIT
//
// A very small DOM helper. Text always goes through textContent, never innerHTML,
// so nothing in a document can become markup.

type Child = Node | string | null | undefined | false;

export interface Attrs {
  class?: string | undefined;
  id?: string | undefined;
  href?: string | undefined;
  download?: string | undefined;
  scope?: 'row' | 'col' | undefined;
  'aria-current'?: 'page' | 'true' | undefined;
  'aria-hidden'?: 'true' | undefined;
  'aria-live'?: 'polite' | undefined;
}

export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  attrs: Attrs = {},
  ...children: Child[]
): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (v !== undefined) node.setAttribute(k, v);
  append(node, children);
  return node;
}

export function append(parent: Node, children: Child[]): void {
  for (const c of children) {
    if (c === null || c === undefined || c === false) continue;
    parent.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
  }
}

export function clear(node: Element): void {
  while (node.firstChild) node.removeChild(node.firstChild);
}
