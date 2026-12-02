"use client";

import { useEffect, useState } from "react";
import {
  Drawer,
  Form,
  Input,
  Button,
  Typography,
  Divider,
  Space,
  Tag,
} from "antd";
import {
  EditOutlined,
  PlusOutlined,
  InfoCircleOutlined,
} from "@ant-design/icons";

const { Text } = Typography;

export interface ColumnDef {
  key: string;
  title: string;
}

export type DrawerAction = "add" | "edit";
function isMetadataColumn(key: string): boolean {
  return key === "id" || /^_.+_$/.test(key);
}

interface EditDrawerProps {
  open: boolean;
  onClose: () => void;
  action: DrawerAction;
  selectedRow: Record<string, unknown> | null;
  columns: ColumnDef[];
  onSave: (
    values: Record<string, unknown>,
    isNew: boolean,
  ) => void | Promise<void>;
  persisted?: boolean;
}

export default function EditDrawer({
  open,
  onClose,
  action,
  selectedRow,
  columns,
  onSave,
  persisted = false,
}: EditDrawerProps) {
  const [form] = Form.useForm();

  useEffect(() => {
    if (!open) return;
    form.resetFields();
    if (action === "edit" && selectedRow) {
      const initial: Record<string, unknown> = {};
      columns
        .filter((c) => !isMetadataColumn(c.key))
        .forEach((c) => {
          initial[c.key] = selectedRow[c.key] ?? "";
        });
      form.setFieldsValue(initial);
    }
  }, [open, action, selectedRow, columns, form]);

  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    const values = form.getFieldsValue();
    setSaving(true);
    try {
      await onSave(values, action === "add");
      onClose();
    } catch {
      // keep the drawer open so the user does not lose their input;
      // DataTable already surfaces the error via a toast.
    } finally {
      setSaving(false);
    }
  };

  const formColumns = columns.filter((c) => !isMetadataColumn(c.key));
  const readOnlyColumns = columns;

  const drawerTitle = action === "add" ? "Add New Row" : "Edit Row";

  return (
    <Drawer
      title={
        <Space>
          {action === "add" ? <PlusOutlined /> : <EditOutlined />}
          {drawerTitle}
        </Space>
      }
      placement="right"
      open={open}
      onClose={onClose}
      styles={{
        wrapper: { width: 420 },
        body: { paddingBottom: 0 },
        footer: { padding: "16px 24px" },
      }}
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
          display: "flex",
          alignItems: "center",
          gap: 6,
          background: "rgba(22,119,255,0.06)",
          border: "1px solid rgba(22,119,255,0.2)",
          borderRadius: 6,
          padding: "8px 12px",
          marginBottom: 20,
          fontSize: 12,
          color: "#1677ff",
        }}
      >
        <InfoCircleOutlined />
        {persisted
          ? "Changes are saved directly to the database."
          : "Changes are saved locally until a backend write API is connected."}
      </div>

      {action === "edit" && selectedRow && (
        <>
          <Text
            type="secondary"
            style={{
              fontSize: 11,
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              fontWeight: 600,
            }}
          >
            Selected Row
          </Text>
          <div
            style={{
              background: "var(--content-bg, #f8fafc)",
              border: "1px solid var(--border-color, #e2e8f0)",
              borderRadius: 8,
              padding: "12px 14px",
              marginTop: 8,
              marginBottom: 20,
            }}
          >
            {readOnlyColumns.map((col) => (
              <div
                key={col.key}
                style={{
                  display: "flex",
                  gap: 10,
                  marginBottom: 6,
                  alignItems: "flex-start",
                }}
              >
                <Text
                  type="secondary"
                  style={{
                    fontSize: 12,
                    minWidth: 110,
                    flexShrink: 0,
                    paddingTop: 1,
                  }}
                >
                  {col.title}
                </Text>
                <Tag
                  style={{
                    margin: 0,
                    maxWidth: 220,
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    fontSize: 12,
                  }}
                >
                  {String(selectedRow[col.key] ?? "—")}
                </Tag>
              </div>
            ))}
          </div>
          <Divider style={{ margin: "0 0 20px" }} />
        </>
      )}

      <Text
        type="secondary"
        style={{
          fontSize: 11,
          textTransform: "uppercase",
          letterSpacing: "0.06em",
          fontWeight: 600,
        }}
      >
        {action === "add" ? "New Row Values" : "Edit Values"}
      </Text>

      <Form form={form} layout="vertical" style={{ marginTop: 12 }}>
        {formColumns.map((col) => (
          <Form.Item
            key={col.key}
            name={col.key}
            label={col.title}
            style={{ marginBottom: 14 }}
          >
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
