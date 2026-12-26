// SPDX-License-Identifier: MIT

/**
 * App state, held in memory for the length of a visit and nowhere else.
 *
 * The only network calls this app makes are same-origin reads of its own
 * committed archive (3F D-02). Nothing about the reader is sent anywhere, there
 * is no account, and there is nothing to upload — everything being read was
 * published in this repository before the page loaded.
 */

import {
  DEFAULT_TREND_COLUMN,
  isFeeDocument,
  isRateSeries,
  isReport,
  isSnapshot,
  isStudy,
  validateReport,
  validateStudy,
  validateSnapshot,
  type FeeDocument,
  type HorizonName,
  type RateSeries,
  type ReportDocument,
  type Snapshot,
  type StudyDocument,
} from './shim.ts';

/** One fund, as the index describes it. Enough to list and route without a fetch. */
export interface IndexFund {
  ticker: string;
  name: string;
  issuer: string;
  category: 'options_integrated' | 'managed_futures';
  defined_outcome_caveat: boolean;
  named_benchmark: string | null;
  benchmark_source: string;
  benchmark_note?: string;
  months: string[];
  latest: string | null;
  benchmarks: string[];
  coverage: Snapshot['coverage'] | null;
}

export interface ArchiveIndex {
  app: 'Third Floor';
  schema_version: string;
  anchors: string[];
  universal_anchor: string;
  funds: IndexFund[];
  totals: { tracked: number; with_snapshots: number; snapshots: number };
}

export interface State {
  index: ArchiveIndex | null;
  /** Snapshots already fetched this visit, keyed `TICKER/YYYY-MM`. */
  readonly loaded: Map<string, Snapshot>;
  /** Report files already fetched this visit, keyed the same way. */
  readonly reports: Map<string, ReportDocument>;
  ticker: string | null;
  month: string | null;
  benchmark: string | null;
  /** The window the capture-over-time section reads, kept across a change of month. */
  trendColumn: HorizonName;
  /** Fee files already fetched this visit, keyed `TICKER/YYYY-MM`. Null where none was published. */
  readonly fees: Map<string, FeeDocument | null>;
  /** The two rate series, read once a visit. */
  rates: { cpi: RateSeries; bills: RateSeries } | null;
  /**
   * Whether the adviser's fee is taken off (3F D-23). On by default: most people
   * reach these funds through an adviser. Kept across a change of fund or month.
   */
  adviser: boolean;
}

export const state: State = {
  index: null,
  loaded: new Map(),
  reports: new Map(),
  ticker: null,
  month: null,
  benchmark: null,
  trendColumn: DEFAULT_TREND_COLUMN,
  fees: new Map(),
  rates: null,
  adviser: true,
};

export function snapshotKey(ticker: string, month: string): string {
  return `${ticker}/${month}`;
}

/**
 * Read the archive index.
 *
 * A static site cannot list a directory, so this is what the page reads first
 * and everything else follows from.
 */
export async function loadIndex(): Promise<ArchiveIndex> {
  if (state.index) return state.index;

  const response = await fetch('./data/index.json');
  if (!response.ok) {
    throw new Error('The list of funds could not be read. The site may still be publishing.');
  }
  const parsed = (await response.json()) as ArchiveIndex;
  if (!parsed || !Array.isArray(parsed.funds)) {
    throw new Error('The list of funds could not be read.');
  }
  state.index = parsed;
  return parsed;
}

export function findFund(ticker: string): IndexFund | null {
  return state.index?.funds.find((f) => f.ticker === ticker.toUpperCase()) ?? null;
}

/**
 * Read one snapshot from the archive.
 *
 * The path is relative throughout, so the page works opened from a `file://`
 * path and served from a project-page subpath without a rebuild (SF-19). A
 * document that does not validate is refused rather than rendered: half a
 * report is harder to read than none, and this reader has no way to tell which
 * half was wrong.
 */
export async function loadSnapshot(ticker: string, month: string): Promise<Snapshot> {
  const key = snapshotKey(ticker, month);
  const already = state.loaded.get(key);
  if (already) return already;

  const response = await fetch(`./data/${ticker}/${month}.json`);
  if (!response.ok) {
    throw new Error(`No report was published for ${ticker} covering ${month}.`);
  }

  const parsed: unknown = await response.json();
  if (!isSnapshot(parsed)) {
    const problems = validateSnapshot(parsed)
      .map((p) => `${p.path}: ${p.message}`)
      .join('; ');
    throw new Error(`The report for ${ticker} ${month} could not be read — ${problems}`);
  }

  state.loaded.set(key, parsed);
  return parsed;
}

/**
 * Read one report file: what the page leads with (3F D-17).
 *
 * The same rules as a snapshot. A relative path, and a document that does not
 * validate is refused rather than rendered.
 */
export async function loadReport(ticker: string, month: string): Promise<ReportDocument> {
  const key = snapshotKey(ticker, month);
  const already = state.reports.get(key);
  if (already) return already;

  const response = await fetch(`./data/_reports/${ticker}/${month}.json`);
  if (!response.ok) {
    throw new Error(`No report was published for ${ticker} covering ${month}.`);
  }

  const parsed: unknown = await response.json();
  if (!isReport(parsed)) {
    const problems = validateReport(parsed)
      .map((p) => `${p.path}: ${p.message}`)
      .join('; ');
    throw new Error(`The report for ${ticker} ${month} could not be read — ${problems}`);
  }

  state.reports.set(key, parsed);
  return parsed;
}

/**
 * The selected reports (3F D-25), newest first. Each is one frozen document in
 * data/_studies/, and scripts/validate-studies.mjs checks this list against the
 * folder in both directions, so the front page never links to a missing file.
 */
export const SELECTED_REPORTS: readonly string[] = ['gain-exposure-2026-11-23'];

/** Reports the owner replaced on the site, each to the one that replaced it (3F D-26). Old links keep working. */
export const SUPERSEDED_REPORTS: Readonly<Record<string, string>> = { 'gain-exposure-2026-11': 'gain-exposure-2026-11-23' };

const studies = new Map<string, StudyDocument>();

/** Read one selected report, refused rather than half-drawn if it does not check out. */
export async function loadStudy(id: string): Promise<StudyDocument> {
  const already = studies.get(id);
  if (already) return already;
  const response = await fetch(`./data/_studies/${id}.json`);
  if (!response.ok) throw new Error(`The selected report ${id} could not be read.`);
  const parsed: unknown = await response.json();
  if (!isStudy(parsed)) {
    const problems = validateStudy(parsed).slice(0, 3).map((p) => `${p.path}: ${p.message}`).join('; ');
    throw new Error(`The selected report ${id} does not check out — ${problems}`);
  }
  studies.set(id, parsed);
  return parsed;
}

/**
 * Read one month's fee file (3F D-22). A missing or unreadable one is null, not
 * an error: the returns are already after the fund's costs, so the page loses a
 * line of disclosure and nothing else.
 */
export async function loadFees(ticker: string, month: string): Promise<FeeDocument | null> {
  const key = snapshotKey(ticker, month);
  if (state.fees.has(key)) return state.fees.get(key) ?? null;
  let parsed: unknown = null;
  try {
    const response = await fetch(`./data/_fees/${ticker}/${month}.json`);
    if (response.ok) parsed = await response.json();
  } catch {
    parsed = null;
  }
  const doc = isFeeDocument(parsed) ? parsed : null;
  state.fees.set(key, doc);
  return doc;
}

/** Consumer prices and bill rates (3F D-23), read once a visit. Throws if either is unusable. */
export async function loadRates(): Promise<{ cpi: RateSeries; bills: RateSeries }> {
  if (state.rates) return state.rates;
  const [cpi, bills] = await Promise.all(
    ['CPIAUCNS', 'DGS3MO'].map(async (id) => {
      const response = await fetch(`./data/_rates/${id}.json`);
      if (!response.ok) throw new Error('The consumer price and bill-rate figures could not be read.');
      const parsed: unknown = await response.json();
      if (!isRateSeries(parsed)) throw new Error('The consumer price and bill-rate figures could not be read.');
      return parsed;
    }),
  );
  state.rates = { cpi: cpi!, bills: bills! };
  return state.rates;
}

/** One file in paper/, as its index lists it (3F D-27). */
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
