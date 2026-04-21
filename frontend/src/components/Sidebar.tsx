import { API_BASE_URL } from "../api";
import type { ArtifactPayload, FileInfo, KPIItem, SchemaSummary } from "../types";

interface SidebarProps {
  fileInfo: FileInfo;
  kpis: KPIItem[];
  schema: SchemaSummary;
  artifacts: ArtifactPayload[];
  onReset: () => Promise<void> | void;
}

export function Sidebar({ fileInfo, kpis, schema, artifacts, onReset }: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="sidebar-section">
        <div className="eyebrow">Dataset</div>
        <h2>{fileInfo.filename}</h2>
        <p className="subtle">
          {fileInfo.file_type.toUpperCase()} file with {fileInfo.rows.toLocaleString()} rows and{" "}
          {fileInfo.columns.toLocaleString()} columns.
        </p>
        <button type="button" className="secondary-button" onClick={() => void onReset()}>
          Upload new file
        </button>
      </div>

      <div className="sidebar-section">
        <div className="eyebrow">KPI</div>
        <div className="kpi-grid">
          {kpis.map((item) => (
            <div className="kpi-card" key={item.key}>
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
      </div>

      <div className="sidebar-section">
        <div className="eyebrow">Schema</div>
        <ul className="tag-list">
          {schema.numeric_columns.map((column) => (
            <li key={`num-${column}`}># {column}</li>
          ))}
          {schema.categorical_columns.map((column) => (
            <li key={`cat-${column}`}>Aa {column}</li>
          ))}
          {schema.datetime_columns.map((column) => (
            <li key={`dt-${column}`}>T {column}</li>
          ))}
        </ul>
      </div>

      <div className="sidebar-section">
        <div className="eyebrow">Artifacts</div>
        {artifacts.length === 0 ? (
          <p className="subtle">Belum ada file hasil ekspor.</p>
        ) : (
          <ul className="artifact-list">
            {artifacts.map((artifact) => (
              <li key={artifact.id}>
                <a href={`${API_BASE_URL}${artifact.download_url}`} target="_blank" rel="noreferrer">
                  {artifact.name}
                </a>
              </li>
            ))}
          </ul>
        )}
      </div>
    </aside>
  );
}
