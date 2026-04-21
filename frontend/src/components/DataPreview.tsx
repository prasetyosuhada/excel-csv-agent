import type { PreviewData } from "../types";

interface DataPreviewProps {
  preview: PreviewData;
}

export function DataPreview({ preview }: DataPreviewProps) {
  return (
    <section className="panel">
      <div className="panel-header">
        <div>
          <h3>Preview</h3>
          <p className="subtle">Sample rows from the active working dataset.</p>
        </div>
      </div>

      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              {preview.columns.map((column) => (
                <th key={column}>{column}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {preview.rows.map((row, rowIndex) => (
              <tr key={`row-${rowIndex}`}>
                {preview.columns.map((column) => (
                  <td key={`${rowIndex}-${column}`}>{String(row[column] ?? "-")}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
