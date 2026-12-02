'use client';

import { useEffect, useMemo, useState } from 'react';
import { Drawer, Form, Input, Select, Button, Typography, Divider, Space, Tag, Tooltip } from 'antd';
import { EditOutlined, PlusOutlined, InfoCircleOutlined, LockOutlined, LinkOutlined } from '@ant-design/icons';
import {
  businessColumns,
  fetchLookups,
  relationshipLabel,
  type ColDetail,
  type ColRelationship,
  type LkpTableDetail,
  type LookupRecord,
} from '~/lib/api';

const { Text } = Typography;

export interface ColumnDef {
  key: string;
  title: string;
}

export type DrawerAction = 'add' | 'edit';

interface EditDrawerProps {
  open: boolean;
  onClose: () => void;
  action: DrawerAction;
  selectedRow: Record<string, unknown> | null;
  /** Used for sample data, where there is no registry definition. */
  columns: ColumnDef[];
  /**
   * Registry definition from /info. When present the form is built from it:
   * business columns only, typed inputs, required/immutable rules, and
   * pickers for relationship columns.
   */
  tableInfo?: LkpTableDetail | null;
  onSave: (values: Record<string, unknown>, isNew: boolean) => void | Promise<void>;
  persisted?: boolean;
}

// Metadata worth showing in the read-only summary of the selected row.
const SUMMARY_META = ['record_start_dttm', 'modified_by_user_id'] as const;
const META_LABELS: Record<string, string> = {
  record_start_dttm: 'Last modified',
  modified_by_user_id: 'Modified by',
};

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'boolean') return value ? 'True' : 'False';
  return String(value);
}

/** Form-friendly initial value: booleans stay booleans for the Select, null -> undefined. */
function toFormValue(value: unknown, col: ColDetail): unknown {
  if (value === null || value === undefined) return undefined;
  if (col.datatype === 'bool') return typeof value === 'boolean' ? value : String(value) === 'true';
  return String(value);
}

function placeholderFor(col: ColDetail): string {
  switch (col.datatype) {
    case 'int':
      return 'Whole number';
    case 'float':
    case 'numeric':
      return 'Number';
    case 'date':
      return 'YYYY-MM-DD';
    case 'time':
      return 'HH:MM:SS';
    case 'datetime':
      return 'YYYY-MM-DDTHH:MM:SSZ';
    case 'uuid':
      return 'UUID';
    default:
      return col.nullable ? 'Optional' : 'Required';
  }
}

// ---------------------------------------------------------------------------
// Relationship picker
// ---------------------------------------------------------------------------

// One request per target table per page load, shared across drawer openings.
const targetCache = new Map<string, Promise<LookupRecord[]>>();

function loadTarget(rel: ColRelationship): Promise<LookupRecord[]> {
  const key = `${rel.target_schema}.${rel.target_table}`;
  let pending = targetCache.get(key);
  if (!pending) {
    pending = fetchLookups(
      { schema_name: rel.target_schema, table_name: rel.target_table },
      { limit: 10000 },
    ).then((res) => res.data);
    pending.catch(() => targetCache.delete(key)); // allow a retry next time
    targetCache.set(key, pending);
  }
  return pending;
}

interface RelationshipSelectProps {
  rel: ColRelationship;
  value?: string;
  onChange?: (value: string | undefined) => void;
  disabled?: boolean;
}

/**
 * Relationship columns (parent_key, country_key, ...) hold another record's
 * 64-char lookup_hk. Nobody should type those; pick the record by its display
 * columns instead.
 */
function RelationshipSelect({ rel, value, onChange, disabled }: RelationshipSelectProps) {
  const [rows, setRows] = useState<LookupRecord[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    loadTarget(rel)
      .then((data) => !cancelled && setRows(data))
      .catch(() => !cancelled && setFailed(true));
    return () => {
      cancelled = true;
    };
  }, [rel]);

  const options = useMemo(() => {
    if (!rows) return [];
    const allowed = new Set(rel.target_codesets);
    return rows
      .filter((r) => allowed.size === 0 || allowed.has(r.codeset_name))
      .map((r) => ({ value: r.lookup_hk, label: relationshipLabel(r, rel) }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, [rows, rel]);

  if (failed) {
    // Fall back to the raw key rather than blocking the edit.
    return (
      <Input
        value={value}
        onChange={(e) => onChange?.(e.target.value || undefined)}
        disabled={disabled}
        placeholder={`lookup_hk from ${rel.target_table} (could not load options)`}
      />
    );
  }

  return (
    <Select
      showSearch
      allowClear
      loading={rows === null}
      disabled={disabled}
      value={value}
      onChange={(v) => onChange?.(v)}
      options={options}
      optionFilterProp="label"
      placeholder={`Select from ${rel.target_table}`}
      // If the stored key isn't in the list (e.g. deleted target), still show it.
      notFoundContent={rows === null ? 'Loading…' : 'No matching records'}
    />
  );
}

// ---------------------------------------------------------------------------
// Drawer
// ---------------------------------------------------------------------------

export default function EditDrawer({
  open,
  onClose,
  action,
  selectedRow,
  columns,
  tableInfo = null,
  onSave,
  persisted = false,
}: EditDrawerProps) {
  const [form] = Form.useForm();
  const [saving, setSaving] = useState(false);

  const fields = useMemo(() => (tableInfo ? businessColumns(tableInfo) : null), [tableInfo]);

  const relationshipByColumn = useMemo(() => {
    const map = new Map<string, ColRelationship>();
    tableInfo?.relationships.forEach((rel) => map.set(rel.source_column, rel));
    return map;
  }, [tableInfo]);

  useEffect(() => {
    if (!open) return;
    form.resetFields();
    if (action === 'edit' && selectedRow) {
      const initial: Record<string, unknown> = {};
      if (fields) {
        fields.forEach((col) => {
          initial[col.name] = toFormValue(selectedRow[col.name], col);
        });
      } else {
        columns.forEach((c) => {
          initial[c.key] = selectedRow[c.key] ?? '';
        });
      }
      form.setFieldsValue(initial);
    }
  }, [open, action, selectedRow, columns, fields, form]);

  const handleSave = async () => {
    let values: Record<string, unknown>;
    try {
      values = await form.validateFields();
    } catch {
      return; // antd has already marked the invalid fields
    }
    setSaving(true);
    try {
      await onSave(values, action === 'add');
      onClose();
    } catch {
      // Keep the drawer open so the user does not lose their input;
      // DataTable already surfaces the error via a toast.
    } finally {
      setSaving(false);
    }
  };

  const drawerTitle = action === 'add' ? 'Add New Row' : 'Edit Row';

  // Read-only summary of the selected row.
  const summaryRows: { key: string; label: string; value: unknown }[] = useMemo(() => {
    if (!selectedRow) return [];
    if (!fields) {
      return columns.map((c) => ({ key: c.key, label: c.title, value: selectedRow[c.key] }));
    }
    return [
      ...fields.map((c) => ({ key: c.name, label: c.name, value: selectedRow[c.name] })),
      ...SUMMARY_META.map((k) => ({ key: k, label: META_LABELS[k], value: selectedRow[k] })),
    ];
  }, [selectedRow, fields, columns]);

  return (
    <Drawer
      title={
        <Space>
          {action === 'add' ? <PlusOutlined /> : <EditOutlined />}
          {drawerTitle}
        </Space>
      }
      placement="right"
      open={open}
      onClose={onClose}
      styles={{ wrapper: { width: 440 }, body: { paddingBottom: 0 }, footer: { padding: '16px 24px' } }}
      footer={
        <Button
          type="primary"
          block
          size="large"
          loading={saving}
          onClick={handleSave}
          data-testid="button-save-changes"
        >
          Save Changes
        </Button>
      }
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: 6,
          background: 'rgba(22,119,255,0.06)',
          border: '1px solid rgba(22,119,255,0.2)',
          borderRadius: 6,
          padding: '8px 12px',
          marginBottom: 20,
          fontSize: 12,
          color: '#1677ff',
        }}
      >
        <InfoCircleOutlined />
        {persisted
          ? 'Saving writes a new history version of this record.'
          : 'Sample data — changes stay in this browser tab.'}
      </div>

      {action === 'edit' && selectedRow && (
        <>
          <Text
            type="secondary"
            style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.06em', fontWeight: 600 }}
          >
            Selected Row
          </Text>
          <div
            style={{
              background: 'var(--content-bg, #f8fafc)',
              border: '1px solid var(--border-color, #e2e8f0)',
              borderRadius: 8,
              padding: '12px 14px',
              marginTop: 8,
              marginBottom: 20,
            }}
          >
            {summaryRows.map((row) => (
              <div
                key={row.key}
                style={{ display: 'flex', gap: 10, marginBottom: 6, alignItems: 'flex-start' }}
              >
                <Text type="secondary" style={{ fontSize: 12, minWidth: 130, flexShrink: 0, paddingTop: 1 }}>
                  {row.label}
                </Text>
                <Tag
                  style={{
                    margin: 0,
                    maxWidth: 220,
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    fontSize: 12,
                  }}
                >
                  {displayValue(row.value)}
                </Tag>
              </div>
            ))}
          </div>
          <Divider style={{ margin: '0 0 20px' }} />
        </>
      )}

      <Text
        type="secondary"
        style={{ fontSize: 11, textTransform: 'uppercase', letterSpacing: '0.06em', fontWeight: 600 }}
      >
        {action === 'add' ? 'New Row Values' : 'Edit Values'}
      </Text>

      <Form form={form} layout="vertical" style={{ marginTop: 12 }} requiredMark>
        {fields
          ? fields.map((col) => {
              // codeset_name and the primary code form the record's key; they
              // can be set on create but never changed afterwards.
              const locked = action === 'edit' && !col.editable;
              const rel = relationshipByColumn.get(col.name);
              const isCodeset = col.name === 'codeset_name' && (tableInfo?.codesets.length ?? 0) > 0;

              let input: React.ReactNode;
              if (isCodeset) {
                input = (
                  <Select
                    disabled={locked}
                    placeholder="Select a codeset"
                    options={tableInfo!.codesets.map((c) => ({
                      value: c.name,
                      label: c.description ? `${c.name} - ${c.description}` : c.name,
                    }))}
                    data-testid={`input-field-${col.name}`}
                  />
                );
              } else if (rel) {
                input = <RelationshipSelect rel={rel} disabled={locked} />;
              } else if (col.datatype === 'bool') {
                input = (
                  <Select
                    disabled={locked}
                    allowClear={col.nullable}
                    placeholder={col.nullable ? 'Not set' : 'Choose'}
                    options={[
                      { value: true, label: 'True' },
                      { value: false, label: 'False' },
                    ]}
                    data-testid={`input-field-${col.name}`}
                  />
                );
              } else {
                input = (
                  <Input
                    disabled={locked}
                    placeholder={placeholderFor(col)}
                    inputMode={
                      col.datatype === 'int' || col.datatype === 'float' || col.datatype === 'numeric'
                        ? 'decimal'
                        : undefined
                    }
                    data-testid={`input-field-${col.name}`}
                  />
                );
              }

              return (
                <Form.Item
                  key={col.name}
                  name={col.name}
                  label={
                    <Space size={6}>
                      {col.name}
                      {rel && (
                        <Tooltip title={`References ${rel.target_schema}.${rel.target_table}`}>
                          <LinkOutlined style={{ color: '#94a3b8' }} />
                        </Tooltip>
                      )}
                      {locked && (
                        <Tooltip title="Part of the record key. To change it, delete this record and create a new one.">
                          <LockOutlined style={{ color: '#94a3b8' }} />
                        </Tooltip>
                      )}
                    </Space>
                  }
                  rules={
                    col.nullable || locked
                      ? []
                      : [
                          {
                            required: true,
                            // Whitespace-only counts as empty; the backend strips it.
                            validator: (_, v) =>
                              v === undefined || v === null || (typeof v === 'string' && v.trim() === '')
                                ? Promise.reject(new Error(`${col.name} is required`))
                                : Promise.resolve(),
                          },
                        ]
                  }
                  style={{ marginBottom: 14 }}
                >
                  {input}
                </Form.Item>
              );
            })
          : columns.map((col) => (
              <Form.Item key={col.key} name={col.key} label={col.title} style={{ marginBottom: 14 }}>
                <Input
                  placeholder={`Enter ${col.title.toLowerCase()}…`}
                  data-testid={`input-field-${col.key}`}
                />
              </Form.Item>
            ))}
      </Form>
    </Drawer>
  );
}
