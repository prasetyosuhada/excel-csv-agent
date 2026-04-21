import Plot from "react-plotly.js";

import type { ChartPayload } from "../types";

interface ChartGridProps {
  charts: ChartPayload[];
}

export function ChartGrid({ charts }: ChartGridProps) {
  if (charts.length === 0) {
    return (
      <section className="panel">
        <h3>Charts</h3>
        <p className="subtle">Belum ada chart. Coba minta agent membuat visualisasi baru.</p>
      </section>
    );
  }

  return (
    <section className="chart-grid">
      {charts.map((chart) => (
        <article className="panel chart-card" key={chart.id}>
          <div className="panel-header">
            <div>
              <h3>{chart.title}</h3>
              <p className="subtle">{chart.description}</p>
            </div>
            <span className="pill">{chart.source}</span>
          </div>
          <Plot
            data={chart.figure.data as any}
            layout={{
              autosize: true,
              paper_bgcolor: "rgba(0,0,0,0)",
              plot_bgcolor: "rgba(0,0,0,0)",
              margin: { t: 48, r: 24, l: 48, b: 48 },
              ...chart.figure.layout,
            } as any}
            style={{ width: "100%", height: "320px" }}
            useResizeHandler
            config={{ displaylogo: false, responsive: true }}
          />
        </article>
      ))}
    </section>
  );
}
