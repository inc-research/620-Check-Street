// SPDX-License-Identifier: MIT
//
// Reads the paper: its index, then the files that lists. All from this site.

/** One file in paper/, as its index lists it. */
export interface PaperFile {
  path: string;
  kind: 'document' | 'data' | 'figure';
  title: string;
  summary: string;
  size: string;
}

export interface PaperIndex {
  about: string;
  topics: string[];
  facts: { label: string; value: string }[];
  files: PaperFile[];
  revisions: { version: string; date: string; title: string; changes: string[] }[];
  questions: { title: string; label: string; body: string; settles: string }[];
}

let paperIndex: PaperIndex | null = null;
const paperFiles = new Map<string, string>();

export async function loadPaperIndex(): Promise<PaperIndex> {
  if (paperIndex) return paperIndex;
  const response = await fetch('./paper/index.json');
  if (!response.ok) throw new Error('The paper could not be read. The site may still be publishing.');
  const parsed = (await response.json()) as PaperIndex;
  if (!parsed || !Array.isArray(parsed.files) || !parsed.revisions?.length) throw new Error('The paper could not be read.');
  paperIndex = parsed;
  return parsed;
}

/** Read one listed file. Only paths in the index are ever asked for. */
export async function loadPaperFile(file: PaperFile): Promise<string> {
  if (file.kind === 'figure') return '';
  const already = paperFiles.get(file.path);
  if (already !== undefined) return already;
  const response = await fetch(`./paper/${file.path}`);
  if (!response.ok) throw new Error(`${file.title} could not be read.`);
  const text = await response.text();
  paperFiles.set(file.path, text);
  return text;
}
