'use client';

import { useParams, notFound } from 'next/navigation';
import { useEffect, useState, useCallback, useMemo, useRef, type ReactNode } from 'react';
import { Alert, Result, Button, Tag } from 'antd';
import type { ColumnsType } from 'antd/es/table';
import DataTable from '~/components/DataTable';
import { useTables, DEV_SCHEMA } from '~/components/TablesProvider';
import { useAuth } from '~/lib/authContext';
import {
  ApiError,
  fetchLkpTableInfo,
  fetchLookups,
  fetchMappings,
  hasPermission,
  qualifiedName,
  relationshipLabel,
  type ColDetail,
  type LkpTableDetail,
  type LookupRecord,
  type MappingDetail,
  type TableRef,
} from '~/lib/api';
import { getTableData, getColumns, type TableName } from '~/lib/tableRegistry';
import { recordVisit } from '~/lib/userTables';

/** Backend maximum per request. Reference tables are expected to fit in one page. */
const PAGE_LIMIT = 10000;

type Row = Record<string, unknown> & { id: string };

function safeDecode(segment: string): string {
  try {
    return decodeURIComponent(segment);
  } catch {
    return segment;
  }
}

// Ant Design renders a raw boolean as nothing, so booleans get a tag, nulls a
// muted dash, timestamps local time, and objects JSON.
function renderCellValue(value: unknown, col?: ColDetail): ReactNode {
  if (typeof value === 'boolean') {
    return (
      <Tag color={value ? 'green' : 'default'} style={{ margin: 0 }}>
        {value ? 'True' : 'False'}
      </Tag>
    );
  }
  if (value === null || value === undefined || value === '') {
    return <span style={{ color: '#cbd5e1' }}>—</span>;
  }
  if (col?.datatype === 'datetime' && typeof value === 'string') {
    const d = new Date(value);
    if (!Number.isNaN(d.getTime())) return <span title={value}>{d.toLocaleString()}</span>;
  }
  if (typeof value === 'object') {
    return <span style={{ fontFamily: 'monospace', fontSize: 12 }}>{JSON.stringify(value)}</span>;
  }
  return String(value);
}

/** Business columns first (as the registry orders them), then metadata, key last. */
const ROLE_ORDER: Record<ColDetail['role'], number> = { BUSINESS: 0, METADATA: 1, KEY: 2 };

/** column name -> (referenced lookup_hk -> display label) */
type RelationshipLabels = Map<string, Map<string, string>>;

/**
 * Relationship columns store another record's 64-char lookup_hk. Fetch each
 * referenced table once and map keys to labels so the grid shows
 * "US - United States" instead of a hash. A failed fetch just leaves that
 * column showing raw keys.
 */
async function loadRelationshipLabels(
  info: LkpTableDetail,
  ownRows: LookupRecord[],
): Promise<RelationshipLabels> {
  const byTarget = new Map<string, Promise<LookupRecord[] | null>>();
  const result: RelationshipLabels = new Map();

  await Promise.all(
    info.relationships.map(async (rel) => {
      const target = `${rel.target_schema}.${rel.target_table}`;
      let pending = byTarget.get(target);
      if (!pending) {
        pending =
          rel.target_schema === info.schema_name && rel.target_table === info.table_name
            ? Promise.resolve(ownRows) // self-reference, e.g. geography.parent_key
            : fetchLookups(
                { schema_name: rel.target_schema, table_name: rel.target_table },
                { limit: PAGE_LIMIT },
              )
                .then((p) => p.data)
                .catch(() => null);
        byTarget.set(target, pending);
      }
      const targetRows = await pending;
      if (!targetRows) return;
      result.set(
        rel.source_column,
        new Map(targetRows.map((r) => [r.lookup_hk, relationshipLabel(r, rel)])),
      );
    }),
  );
  return result;
}

function buildColumns(info: LkpTableDetail, relLabels: RelationshipLabels): ColumnsType<Row> {
  return [...info.columns]
    .sort((a, b) => ROLE_ORDER[a.role] - ROLE_ORDER[b.role])
    .map((col) => {
      const labels = relLabels.get(col.name);
      return {
        title: col.name,
        dataIndex: col.name,
        key: col.name,
        width: col.role === 'KEY' ? 200 : 160,
        ellipsis: true,
        render: (value: unknown) => {
          if (labels && typeof value === 'string' && value) {
            const label = labels.get(value);
            return label ? (
              <span title={value}>{label}</span>
            ) : (
              // Points at a key that no longer exists in the target table.
              <span title={`Unresolved reference: ${value}`} style={{ color: '#d97706' }}>
                {value.slice(0, 12)}…
              </span>
            );
          }
          return renderCellValue(value, col);
        },
      };
    });
}

// ---------------------------------------------------------------------------
// Source view: the source-system codes mapped onto this table's records
// (mapping.source_reference_map), shown in the same DataTable as the data so
// the sidebar toggle swaps between them in place. Read-only: the backend's
// mapping write routes are still stubs.
// ---------------------------------------------------------------------------

/** Mirrors Settings.DEFAULT_RECORD_CODE on the backend. */
const DEFAULT_RECORD_CODE = 'UNMAPPED';

interface StandardRecord {
  code: string;
  label: string;
}

/**
 * Current mappings for every codeset stored in this table, each joined to the
 * standard record it points at. The table's own records are re-fetched with
 * the default record included, because a source code mapped to UNMAPPED
 * points at that record and would otherwise look like a broken reference.
 */
async function loadSourceRows(info: LkpTableDetail, ref: TableRef): Promise<Row[]> {
  const [pages, standard] = await Promise.all([
    Promise.all(info.codesets.map((c) => fetchMappings(c.name, { limit: PAGE_LIMIT }))),
    fetchLookups(ref, { limit: PAGE_LIMIT, keepDefaultRecord: true }),
  ]);

  const byKey = new Map<string, StandardRecord>(
    standard.data.map((r) => {
      const code = String(r[info.primary_code] ?? '');
      const decode = r[info.primary_decode];
      return [r.lookup_hk, { code, label: decode ? `${code} - ${decode}` : code }];
    }),
  );

  return pages
    .flatMap((p) => p.data)
    .map((m: MappingDetail) => {
      const target = m.standard_lookup_hk ? byKey.get(m.standard_lookup_hk) : undefined;
      const mapped_status = !m.standard_lookup_hk
        ? 'unmapped'
        : !target
          ? 'unresolved'
          : target.code === DEFAULT_RECORD_CODE
            ? 'default'
            : 'mapped';
      return {
        ...m,
        id: m.source_reference_hk,
        mapped_to: target?.label ?? '',
        mapped_status,
      };
    });
}

const muted = (v: unknown) =>
  v === '' || v === null || v === undefined ? <span style={{ color: '#cbd5e1' }}>—</span> : String(v);

const mono = (v: unknown) =>
  v ? <span style={{ fontFamily: 'monospace' }}>{String(v)}</span> : muted(v);

const SOURCE_COLUMNS: ColumnsType<Row> = [
  { title: 'codeset_name', dataIndex: 'codeset_name', key: 'codeset_name', width: 150 },
  { title: 'record_source_name', dataIndex: 'record_source_name', key: 'record_source_name', width: 170 },
  { title: 'source_reference_cd', dataIndex: 'source_reference_cd', key: 'source_reference_cd', width: 170, render: mono },
  { title: 'source_reference_name', dataIndex: 'source_reference_name', key: 'source_reference_name', width: 200, render: muted },
  {
    title: 'mapped_to',
    dataIndex: 'mapped_to',
    key: 'mapped_to',
    width: 220,
    render: (label: string, row) => {
      switch (row.mapped_status) {
        case 'unmapped':
          return <Tag color="orange" style={{ margin: 0 }}>Not mapped</Tag>;
        case 'default':
          return <Tag style={{ margin: 0 }}>{DEFAULT_RECORD_CODE}</Tag>;
        case 'unresolved':
          // Points at a lookup record that no longer exists.
          return (
            <Tag color="red" style={{ margin: 0 }} title={String(row.standard_lookup_hk)}>
              Missing record
            </Tag>
          );
        default:
          return <span title={String(row.standard_lookup_hk)}>{label}</span>;
      }
    },
  },
  { title: 'mapping_notes', dataIndex: 'mapping_notes', key: 'mapping_notes', width: 220, render: muted },
  {
    title: 'record_start_dttm',
    dataIndex: 'record_start_dttm',
    key: 'record_start_dttm',
    width: 190,
    render: (v: unknown) => renderCellValue(v, { name: 'record_start_dttm', role: 'METADATA', datatype: 'datetime', nullable: false, editable: false }),
  },
  { title: 'modified_by_user_id', dataIndex: 'modified_by_user_id', key: 'modified_by_user_id', width: 170, render: muted },
  { title: 'published_by_user_id', dataIndex: 'published_by_user_id', key: 'published_by_user_id', width: 170, render: muted },
  { title: 'source_reference_hk', dataIndex: 'source_reference_hk', key: 'source_reference_hk', width: 200, ellipsis: true, render: mono },
  { title: 'standard_lookup_hk', dataIndex: 'standard_lookup_hk', key: 'standard_lookup_hk', width: 200, ellipsis: true, render: mono },
];

/** Hidden by default, under "Admin" in the View menu. */
const SOURCE_ADMIN_COLUMNS = ['published_by_user_id', 'source_reference_hk', 'standard_lookup_hk'];

/** "lkp_billing_frequency" -> "Billing Frequency" */
function toLabel(tableName: string): string {
  return tableName
    .replace(/^lkp_/, '')
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function TablePage() {
  const params = useParams<{ schema: string; table: string }>();
  const schema = safeDecode(params.schema);
  const table = safeDecode(params.table);

  const ref = useMemo<TableRef>(() => ({ schema_name: schema, table_name: table }), [schema, table]);
  const qualified = qualifiedName(ref);
  const isDev = schema === DEV_SCHEMA;

  const { viewMode } = useTables();
  const { permissions } = useAuth();

  const [info, setInfo] = useState<LkpTableDetail | null>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [columns, setColumns] = useState<ColumnsType<Row>>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [missing, setMissing] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const loadIdRef = useRef(0);

  // Source view rows load the first time Source is shown, then stay cached
  // until the table reloads.
  const [sourceRows, setSourceRows] = useState<Row[] | null>(null);
  const [sourceLoading, setSourceLoading] = useState(false);
  const [sourceError, setSourceError] = useState<ApiError | null>(null);
  const sourceIdRef = useRef(0);

  const loadData = useCallback(async () => {
    const myId = ++loadIdRef.current;
    setLoading(true);
    setMissing(false);
    setError(null);
    sourceIdRef.current++; // drop any in-flight source load for the old data
    setSourceRows(null);
    setSourceError(null);
    setSourceLoading(false);

    // Offline sample tables from lib/tableRegistry.ts.
    if (isDev) {
      const mock = getTableData(table as TableName) as Row[] | undefined;
      if (!mock) {
        setMissing(true);
      } else {
        setInfo(null);
        setRows(mock);
        setColumns(getColumns(table as TableName) as ColumnsType<Row>);
        setTotal(mock.length);
        recordVisit(qualified);
      }
      setLoading(false);
      return;
    }

    try {
      const [detail, page] = await Promise.all([
        fetchLkpTableInfo(ref),
        fetchLookups(ref, { limit: PAGE_LIMIT }),
      ]);
      if (myId !== loadIdRef.current) return;

      const relLabels = await loadRelationshipLabels(detail, page.data);
      if (myId !== loadIdRef.current) return;

      setInfo(detail);
      setColumns(buildColumns(detail, relLabels));
      setRows(page.data.map((r: LookupRecord) => ({ ...r, id: r.lookup_hk })));
      setTotal(page.total);
      recordVisit(qualified);
    } catch (err) {
      if (myId !== loadIdRef.current) return;
      if (err instanceof ApiError && err.status === 404) setMissing(true);
      else setError(err instanceof ApiError ? err : new ApiError(0, 'Could not reach the API'));
    } finally {
      if (myId === loadIdRef.current) setLoading(false);
    }
  }, [isDev, ref, table, qualified]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Key and metadata columns are hidden by default, under "Admin" in View.
  const adminColumns = useMemo(
    () => (info ? info.columns.filter((c) => c.role !== 'BUSINESS').map((c) => c.name) : []),
    [info],
  );

  const loadSource = useCallback(async () => {
    if (!info) return;
    const myId = ++sourceIdRef.current;
    setSourceLoading(true);
    setSourceError(null);
    try {
      const rows = await loadSourceRows(info, ref);
      if (myId === sourceIdRef.current) setSourceRows(rows);
    } catch (err) {
      if (myId === sourceIdRef.current) {
        setSourceError(err instanceof ApiError ? err : new ApiError(0, 'Could not reach the API'));
      }
    } finally {
      if (myId === sourceIdRef.current) setSourceLoading(false);
    }
  }, [info, ref]);

  useEffect(() => {
    if (viewMode === 'source' && info && sourceRows === null && !sourceLoading && !sourceError) {
      loadSource();
    }
  }, [viewMode, info, sourceRows, sourceLoading, sourceError, loadSource]);

  const can = useCallback(
    (action: string) => isDev || hasPermission(permissions, 'table', qualified, action),
    [isDev, permissions, qualified],
  );

  if (missing && !loading) notFound();

  if (error && !loading) {
    const forbidden = error.status === 403;
    const authFailed = error.status === 401;
    return (
      <Result
        status={forbidden ? '403' : 'error'}
        title={
          forbidden
            ? "You don't have access to this table"
            : authFailed
              ? 'Your session has expired'
              : 'Could not load this table'
        }
        subTitle={<span style={{ whiteSpace: 'pre-line' }}>{error.message}</span>}
        extra={
          !forbidden && (
            <Button type="primary" onClick={loadData} data-testid="button-retry">
              Try again
            </Button>
          )
        }
        data-testid="result-table-error"
      />
    );
  }

  const title = isDev ? table : toLabel(table);

  if (viewMode === 'source') {
    // Distinct keys on the two DataTables: search text and hidden columns
    // reset when the toggle swaps views.
    return (
      <>
        {sourceError && (
          <Alert
            type="error"
            showIcon
            banner
            message={`Could not load source code mappings: ${sourceError.message}`}
            action={
              <Button size="small" onClick={loadSource} data-testid="button-source-retry">
                Try again
              </Button>
            }
          />
        )}
        <DataTable
          key="source"
          title={title}
          tableName={qualified}
          viewLabel="Source codes"
          data={sourceRows ?? []}
          columns={SOURCE_COLUMNS}
          loading={loading || sourceLoading}
          totalRows={sourceRows?.length ?? 0}
          usingApi={!isDev}
          adminColumns={SOURCE_ADMIN_COLUMNS}
          readOnly
          onRefresh={isDev ? undefined : loadSource}
        />
      </>
    );
  }

  return (
    <>
      {!loading && rows.length < total && (
        <Alert
          type="warning"
          showIcon
          banner
          message={`Showing the first ${rows.length.toLocaleString()} of ${total.toLocaleString()} records. Search and CSV export only cover the loaded rows.`}
        />
      )}
      <DataTable
        key="data"
        title={title}
        tableName={qualified}
        tableRef={isDev ? undefined : ref}
        tableInfo={info}
        data={rows}
        columns={columns}
        loading={loading}
        totalRows={total}
        usingApi={!isDev}
        adminColumns={adminColumns}
        canInsert={can('table:insert')}
        canUpdate={can('table:update')}
        canDelete={can('table:delete')}
        onRefresh={loadData}
      />
    </>
  );
}
