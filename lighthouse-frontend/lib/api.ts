import { getAccessToken } from '~/lib/auth';

/**
 * Client for the Lighthouse RDM backend, /api/v1.
 *
 * Every request goes through the Next.js proxy at /api/proxy, which forwards
 * the path verbatim to FASTAPI_INTERNAL_URL. So `/api/proxy/api/v1/lkp-tables`
 * becomes `<backend>/api/v1/lkp-tables`.
 *
 * Types here mirror lighthouse-backend/app/models/*.py one-to-one. If a model
 * changes on the backend, change it here in the same MR.
 */

const API_BASE_URL = '/api/proxy/api/v1';

// ---------------------------------------------------------------------------
// Response envelopes  (app/models/responses.py)
// ---------------------------------------------------------------------------

export interface ListResponse<T> {
  data: T[];
  count: number;
}

export interface PageResponse<T> extends ListResponse<T> {
  /** Rows matching the query on the server, not just this page. */
  total: number;
  limit: number;
  offset: number;
}

// ---------------------------------------------------------------------------
// Registry models  (app/models/columns.py, codesets.py, lkp_tables.py)
// ---------------------------------------------------------------------------

export type ColRole = 'KEY' | 'METADATA' | 'BUSINESS';

/** Normalised by the backend from pg types via Settings.PG_DATATYPE_MAP. */
export type ColDatatype =
  | 'string'
  | 'int'
  | 'float'
  | 'bool'
  | 'date'
  | 'time'
  | 'datetime'
  | 'numeric'
  | 'uuid';

export interface ColDetail {
  name: string;
  role: ColRole;
  datatype: ColDatatype;
  nullable: boolean;
  /** False for the key, metadata, and the hash-key columns (codeset_name + primary code). */
  editable: boolean;
}

export interface DisplayCol {
  name: string;
  label: string | null;
}

export interface ColRelationship {
  /** Not selected by the relationships query; implied by the table you asked about. */
  source_schema?: string | null;
  source_table?: string | null;
  source_column: string;
  target_schema: string;
  target_table: string;
  target_codesets: string[];
  display_columns: DisplayCol[];
}

export interface CodesetDetail {
  name: string;
  description: string | null;
  has_lookup: boolean;
  lookup_schema: string | null;
  lookup_table: string | null;
  mapping_table: string;
}

export interface LkpTableSummary {
  schema_name: string;
  table_name: string;
  description: string | null;
}

export interface LkpTableDetail extends LkpTableSummary {
  row_count: number;
  key_column: string;
  primary_code: string;
  primary_decode: string;
  columns: ColDetail[];
  codesets: CodesetDetail[];
  relationships: ColRelationship[];
}

// ---------------------------------------------------------------------------
// Data models  (app/models/lookups.py)
// ---------------------------------------------------------------------------

/**
 * One row from a lkp_ table. The fixed fields are on every table; the business
 * columns vary per table and come through the index signature.
 */
export interface LookupRecord {
  /** 64-char SHA-256 of (codeset_name, primary code). The row's identity. */
  lookup_hk: string;
  modified_by_user_id: string | null;
  published_by_user_id: string | null;
  /** ISO-8601 timestamp of the current version. */
  record_start_dttm: string;
  codeset_name: string;
  [column: string]: unknown;
}

export interface UserInfoResponse {
  id: string;
  username: string | null;
  display_name: string | null;
  email: string | null;
  groups: string[];
  permissions: PermissionBlob;
  loaded_at?: string;
}

/** Shape built by app/core/auth/permissions.py. */
export interface PermissionBlob {
  platform?: string[];
  schema?: Record<string, string[]>;
  table?: Record<string, string[]>;
}

/** A lookup table is identified by schema + table, never by table name alone. */
export interface TableRef {
  schema_name: string;
  table_name: string;
}

export function qualifiedName(ref: TableRef): string {
  return `${ref.schema_name}.${ref.table_name}`;
}

function tablePath(ref: TableRef): string {
  return `/lkp-tables/${encodeURIComponent(ref.schema_name)}/${encodeURIComponent(ref.table_name)}`;
}

// ---------------------------------------------------------------------------
// Errors
// ---------------------------------------------------------------------------

interface ValidationIssue {
  loc?: (string | number)[];
  msg?: string;
}

/**
 * Thrown for every non-2xx response. `message` is already human-readable:
 * FastAPI 422 validation arrays are flattened to "field: problem" lines.
 */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function toApiError(res: Response): Promise<ApiError> {
  let message = res.statusText || `HTTP ${res.status}`;
  try {
    const body = (await res.json()) as { detail?: unknown; error?: unknown };
    const detail = body?.detail ?? body?.error;
    if (typeof detail === 'string') {
      message = detail;
    } else if (Array.isArray(detail)) {
      message = (detail as ValidationIssue[])
        .map((issue) => {
          const field = (issue.loc ?? []).filter((p) => p !== 'body').join('.');
          return field ? `${field}: ${issue.msg ?? 'invalid'}` : issue.msg ?? 'invalid';
        })
        .join('\n');
    }
  } catch {
    // No JSON body; keep statusText.
  }
  return new ApiError(res.status, message);
}

// ---------------------------------------------------------------------------
// Transport
// ---------------------------------------------------------------------------

async function request(
  path: string,
  init: { method?: string; body?: unknown } = {},
): Promise<Response> {
  const token = await getAccessToken();
  const headers: Record<string, string> = {};
  if (init.body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${API_BASE_URL}${path}`, {
    method: init.method ?? 'GET',
    headers,
    body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
  });

  if (!res.ok) throw await toApiError(res);
  return res;
}

async function getJson<T>(path: string): Promise<T> {
  const res = await request(path);
  return (await res.json()) as T;
}

function query(params: Record<string, string | number | boolean | string[] | undefined>): string {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined) continue;
    if (Array.isArray(value)) value.forEach((v) => qs.append(key, v));
    else qs.set(key, String(value));
  }
  const s = qs.toString();
  return s ? `?${s}` : '';
}

// ---------------------------------------------------------------------------
// Lookup tables — registry
// ---------------------------------------------------------------------------

/** Tables the caller can list. Pass `schemas` to narrow; omit for all permitted. */
export function fetchLkpTables(schemas?: string[]): Promise<ListResponse<LkpTableSummary>> {
  return getJson(`/lkp-tables${query({ schema: schemas })}`);
}

/** Columns (with roles/types), codesets, relationships and row count, in one call. */
export function fetchLkpTableInfo(ref: TableRef): Promise<LkpTableDetail> {
  return getJson(`${tablePath(ref)}/info`);
}

export function fetchLkpTableCodesets(ref: TableRef): Promise<ListResponse<CodesetDetail>> {
  return getJson(`${tablePath(ref)}/codesets`);
}

export function fetchLkpTableRelationships(ref: TableRef): Promise<ListResponse<ColRelationship>> {
  return getJson(`${tablePath(ref)}/relationships`);
}

// ---------------------------------------------------------------------------
// Lookup tables — records
// ---------------------------------------------------------------------------

export interface FetchLookupsOptions {
  /** 1–10000. Backend default is 1000. */
  limit?: number;
  offset?: number;
  /** Include the reserved UNMAPPED default record. Off by default, as on the backend. */
  keepDefaultRecord?: boolean;
}

export function fetchLookups(
  ref: TableRef,
  { limit, offset, keepDefaultRecord }: FetchLookupsOptions = {},
): Promise<PageResponse<LookupRecord>> {
  return getJson(
    `${tablePath(ref)}/lookups${query({ limit, offset, keep_default_record: keepDefaultRecord })}`,
  );
}

export function fetchLookup(ref: TableRef, lookupKey: string): Promise<LookupRecord> {
  return getJson(`${tablePath(ref)}/lookups/${encodeURIComponent(lookupKey)}`);
}

/**
 * Insert a record. `values` must be exactly the table's BUSINESS columns —
 * the backend model forbids extra keys, so never send lookup_hk or metadata.
 * Use buildLookupPayload() to get this right.
 */
export async function createLookup(
  ref: TableRef,
  values: Record<string, unknown>,
): Promise<LookupRecord> {
  const res = await request(`${tablePath(ref)}/lookups`, { method: 'POST', body: values });
  return (await res.json()) as LookupRecord;
}

/**
 * Update a record. Must include ALL business columns, including the immutable
 * codeset_name and primary code: the backend re-hashes them and rejects the
 * request (422) if they no longer match `lookupKey`.
 *
 * `changed` is false when the backend found nothing different and wrote no
 * new history version (signalled by the `No-Change: true` response header).
 */
export async function updateLookup(
  ref: TableRef,
  lookupKey: string,
  values: Record<string, unknown>,
): Promise<{ record: LookupRecord; changed: boolean }> {
  const res = await request(`${tablePath(ref)}/lookups/${encodeURIComponent(lookupKey)}`, {
    method: 'PUT',
    body: values,
  });
  const record = (await res.json()) as LookupRecord;
  return { record, changed: res.headers.get('No-Change') !== 'true' };
}

/**
 * Retire a record. Removes it from the current-state table and writes a
 * deleted_ind tombstone version to hist_ — history is kept. The backend
 * refuses (409) for the default record or one with active source mappings.
 */
export async function deleteLookup(ref: TableRef, lookupKey: string): Promise<void> {
  await request(`${tablePath(ref)}/lookups/${encodeURIComponent(lookupKey)}`, {
    method: 'DELETE',
  });
}

// ---------------------------------------------------------------------------
// Lookup schemas  (app/models/lkp_schemas.py) — domains like general, claims
// ---------------------------------------------------------------------------

export interface LkpSchemaDetail {
  name: string;
  description: string | null;
  lookup_tables: LkpTableSummary[];
}

export function fetchLkpSchemas(schemas?: string[]): Promise<ListResponse<LkpSchemaDetail>> {
  return getJson(`/lkp-schemas${query({ schema: schemas })}`);
}

// ---------------------------------------------------------------------------
// Source code mappings  (app/models/mappings.py) — mapping.source_reference_map
// ---------------------------------------------------------------------------

/**
 * One source system's code and the standard lookup record it maps to.
 * Read-only for now: the backend's POST/PUT/PATCH/DELETE /mappings routes are
 * still stubs that return success without writing anything.
 */
export interface MappingDetail {
  /** SHA-256 of (codeset_name, record_source_name, source_reference_cd). */
  source_reference_hk: string;
  modified_by_user_id: string | null;
  published_by_user_id: string | null;
  record_start_dttm: string;
  /** 9999-12-31... for the current version. */
  record_end_dttm: string;
  current_ind: boolean;
  deleted_ind: boolean;
  codeset_name: string;
  /** Source system id, e.g. "calypso". */
  record_source_name: string;
  source_reference_cd: string;
  source_reference_name: string | null;
  /** lookup_hk of the standard record in the codeset's lookup table; null = unmapped. */
  standard_lookup_hk: string | null;
  mapping_notes: string | null;
}

export interface FetchMappingsOptions {
  sourceIds?: string[];
  limit?: number;
  offset?: number;
  includeHistoric?: boolean;
  includeTombstones?: boolean;
}

/** Current mappings for one codeset. `codeset_name` is required by the backend. */
export function fetchMappings(
  codesetName: string,
  { sourceIds, limit, offset, includeHistoric, includeTombstones }: FetchMappingsOptions = {},
): Promise<PageResponse<MappingDetail>> {
  return getJson(
    `/mappings${query({
      codeset_name: codesetName,
      source_id: sourceIds,
      limit,
      offset,
      include_historic: includeHistoric,
      include_tombstones: includeTombstones,
    })}`,
  );
}

// ---------------------------------------------------------------------------
// Codesets
// ---------------------------------------------------------------------------

export function fetchCodesets(schemas?: string[]): Promise<ListResponse<CodesetDetail>> {
  return getJson(`/codesets${query({ schema: schemas })}`);
}

export function fetchCodesetInfo(codesetName: string): Promise<CodesetDetail> {
  return getJson(`/codesets/${encodeURIComponent(codesetName)}/info`);
}

// ---------------------------------------------------------------------------
// User
// ---------------------------------------------------------------------------

export function fetchUserInfo(): Promise<UserInfoResponse> {
  return getJson('/user/info');
}

// ---------------------------------------------------------------------------
// Payloads
// ---------------------------------------------------------------------------

function coerceValue(value: unknown, col: ColDetail): unknown {
  if (value === undefined || value === null) return null;

  let v: unknown = value;
  if (typeof v === 'string') {
    const trimmed = v.trim();
    // The backend sets str_min_length=1, so '' is rejected even on nullable
    // columns. An empty input means "no value".
    if (trimmed === '') return null;
    v = trimmed;
  }

  switch (col.datatype) {
    case 'bool': {
      if (typeof v === 'boolean') return v;
      const s = String(v).toLowerCase();
      if (['true', '1', 'yes', 'y'].includes(s)) return true;
      if (['false', '0', 'no', 'n'].includes(s)) return false;
      return v; // let the backend reject it with a proper message
    }
    case 'int': {
      const n = Number(v);
      return Number.isInteger(n) ? n : v;
    }
    case 'float': {
      const n = Number(v);
      return Number.isFinite(n) ? n : v;
    }
    // 'numeric' stays a string: JSON numbers would lose Decimal precision.
    default:
      return v;
  }
}

/** The columns a user supplies values for, in registry order. */
export function businessColumns(info: LkpTableDetail): ColDetail[] {
  return info.columns.filter((c) => c.role === 'BUSINESS');
}

/**
 * Build a create/update body from form values.
 *
 * - Sends only BUSINESS columns (anything else is a 422).
 * - Converts '' to null and coerces bool/int/float from form strings.
 * - On update, immutable columns are taken from the current record rather than
 *   the form, so a stale or tampered input can't trip the hash check.
 */
export function buildLookupPayload(
  info: LkpTableDetail,
  formValues: Record<string, unknown>,
  mode: 'create' | 'update',
  current?: Record<string, unknown> | null,
): Record<string, unknown> {
  const payload: Record<string, unknown> = {};
  for (const col of businessColumns(info)) {
    const source = mode === 'update' && !col.editable && current ? current : formValues;
    payload[col.name] = coerceValue(source[col.name], col);
  }
  return payload;
}

// ---------------------------------------------------------------------------
// Relationships
// ---------------------------------------------------------------------------

/**
 * Human label for a referenced record, built from the relationship's
 * display_columns (e.g. "US - United States"). Falls back to a short key.
 */
export function relationshipLabel(record: Record<string, unknown>, rel: ColRelationship): string {
  const parts = rel.display_columns
    .map((dc) => record[dc.name])
    .filter((v) => v !== null && v !== undefined && v !== '')
    .map(String);
  return parts.length ? parts.join(' - ') : String(record.lookup_hk ?? '').slice(0, 12);
}

// ---------------------------------------------------------------------------
// Permissions — mirrors app/core/auth/authorization.py::has_permission
// ---------------------------------------------------------------------------

const WILDCARD = '*';

function actionMatches(granted: string, required: string) {
  return granted === required || granted === WILDCARD;
}

function scopeMatches(granted: string, required: string | null) {
  if (granted === WILDCARD) return true;
  if (required === null) return false;
  return granted === required || required.startsWith(`${granted}.`);
}

/**
 * Client-side copy of the backend check, for hiding buttons the user can't use.
 * Display only — the backend enforces this again on every request.
 *
 *   hasPermission(perms, 'table', 'reference.lkp_geography', 'table:update')
 */
export function hasPermission(
  perms: PermissionBlob | null | undefined,
  resourceType: 'platform' | 'schema' | 'table',
  scope: string | null,
  action: string,
): boolean {
  if (!perms) return false;

  const platform = perms.platform ?? [];
  if (platform.some((a) => actionMatches(a, WILDCARD) || actionMatches(a, action))) return true;

  const scoped = resourceType === 'platform' ? {} : perms[resourceType] ?? {};
  for (const [grantedScope, actions] of Object.entries(scoped)) {
    if (scopeMatches(grantedScope, scope) && actions.some((a) => actionMatches(a, action))) {
      return true;
    }
  }

  // Schema permissions inherit down to the tables in them.
  if (resourceType === 'table' && scope) {
    for (const [grantedSchema, actions] of Object.entries(perms.schema ?? {})) {
      if (scopeMatches(grantedSchema, scope) && actions.some((a) => actionMatches(a, action))) {
        return true;
      }
    }
  }

  return false;
}

/**
 * Coarse role labels for the header badge. The backend sends a permission
 * blob, not role names, so this infers the closest role from ROLE_ACTIONS.
 */
export function deriveRoles(info: UserInfoResponse): string[] {
  const p = info.permissions;
  if (!p) return [];
  const anyTable = 'reference.*'; // any concrete table scope works with wildcard grants
  if (hasPermission(p, 'table', anyTable, 'table:delete')) return ['admin'];
  if (hasPermission(p, 'table', anyTable, 'table:update')) return ['editor'];
  if (hasPermission(p, 'table', anyTable, 'table:read')) return ['reader'];
  return [];
}

// ---------------------------------------------------------------------------
// Health
// ---------------------------------------------------------------------------

/** Unauthenticated liveness check; does not prove the user can read anything. */
export async function isApiAvailable(): Promise<boolean> {
  try {
    const res = await fetch('/api/proxy/health');
    return res.ok;
  } catch {
    return false;
  }
}
