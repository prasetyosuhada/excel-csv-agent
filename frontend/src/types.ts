export interface FileInfo {
  filename: string;
  file_type: string;
  size_bytes: number;
  rows: number;
  columns: number;
  uploaded_at: string;
}

export interface ColumnSummary {
  name: string;
  dtype: string;
  kind: string;
  null_count: number;
  null_ratio: number;
  sample_values: unknown[];
  summary: Record<string, unknown>;
}

export interface SchemaSummary {
  columns: ColumnSummary[];
  numeric_columns: string[];
  categorical_columns: string[];
  datetime_columns: string[];
}

export interface PreviewData {
  columns: string[];
  rows: Record<string, unknown>[];
}

export interface KPIItem {
  key: string;
  label: string;
  raw_value: number;
  value: string;
}

export interface ChartPayload {
  id: string;
  title: string;
  description: string;
  figure: {
    data: Array<Record<string, unknown>>;
    layout?: Record<string, unknown>;
  };
  source: string;
  created_at: string;
}

export interface ArtifactPayload {
  id: string;
  name: string;
  format: string;
  created_at: string;
  download_url: string;
}

export interface ChatMessage {
  role: string;
  content: string;
  created_at: string;
}

export interface SessionSnapshot {
  session_id: string;
  file_info: FileInfo;
  schema_summary: SchemaSummary;
  preview_rows: PreviewData;
  kpis: KPIItem[];
  charts: ChartPayload[];
  artifacts: ArtifactPayload[];
  chat_history: ChatMessage[];
}

export interface ChatResponse {
  answer: string;
  actions_taken: string[];
  new_charts: ChartPayload[];
  new_artifacts: ArtifactPayload[];
  warnings: string[];
}

export interface HealthResponse {
  status: string;
  llm_configured: boolean;
  model: string;
  mode: string;
  missing_env_vars: string[];
}
