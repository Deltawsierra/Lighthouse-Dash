'use client';

import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { fetchLkpTables, type LkpTableSummary } from '~/lib/api';
import { tableConfigs } from '~/lib/tableRegistry';

/** Schema name used for the offline mock tables in lib/tableRegistry.ts. */
export const DEV_SCHEMA = 'dev';

const DEV_TABLES: LkpTableSummary[] = tableConfigs.map((t) => ({
  schema_name: DEV_SCHEMA,
  table_name: t.key,
  description: 'Offline sample data',
}));

type ApiStatus = 'checking' | 'connected' | 'disconnected';

/** What the table page shows: the rows, or the table's definition. */
export type ViewMode = 'data' | 'source';

interface TablesContextValue {
  tables: LkpTableSummary[];
  tableCount: number | null;
  tablesLoading: boolean;
  apiStatus: ApiStatus;
  viewMode: ViewMode;
  setViewMode: (mode: ViewMode) => void;
}

const TablesContext = createContext<TablesContextValue>({
  tables: [],
  tableCount: null,
  tablesLoading: true,
  apiStatus: 'checking',
  viewMode: 'data',
  setViewMode: () => {},
});

export function TablesProvider({ children }: { children: React.ReactNode }) {
  const [tables, setTables] = useState<LkpTableSummary[]>([]);
  const [tablesLoading, setTablesLoading] = useState(true);
  const [apiStatus, setApiStatus] = useState<ApiStatus>('checking');

  // Lives here rather than in the sidebar because the sidebar sets it and the
  // table page (a sibling, not a child) reads it.
  const [viewMode, setViewMode] = useState<ViewMode>('data');

  useEffect(() => {
    let cancelled = false;
    fetchLkpTables()
      .then((res) => {
        if (cancelled) return;
        setTables(res.data);
        setApiStatus('connected');
      })
      .catch(() => {
        if (cancelled) return;
        setTables(DEV_TABLES);
        setApiStatus('disconnected');
      })
      .finally(() => {
        if (!cancelled) setTablesLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const value = useMemo<TablesContextValue>(
    () => ({
      tables,
      tableCount: tablesLoading ? null : tables.length,
      tablesLoading,
      apiStatus,
      viewMode,
      setViewMode,
    }),
    [tables, tablesLoading, apiStatus, viewMode],
  );

  return <TablesContext.Provider value={value}>{children}</TablesContext.Provider>;
}

export function useTables() {
  return useContext(TablesContext);
}
