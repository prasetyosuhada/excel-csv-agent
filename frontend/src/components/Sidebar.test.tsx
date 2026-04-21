import { render, screen } from "@testing-library/react";

import { Sidebar } from "./Sidebar";

test("renders artifact download links", () => {
  render(
    <Sidebar
      fileInfo={{
        filename: "retail.csv",
        file_type: "csv",
        size_bytes: 120,
        rows: 10,
        columns: 4,
        uploaded_at: new Date().toISOString(),
      }}
      kpis={[
        { key: "rows", label: "Rows", raw_value: 10, value: "10" },
        { key: "columns", label: "Columns", raw_value: 4, value: "4" },
      ]}
      schema={{
        columns: [],
        numeric_columns: ["quantity"],
        categorical_columns: ["country"],
        datetime_columns: ["order_date"],
      }}
      artifacts={[
        {
          id: "artifact-1",
          name: "agent_export.xlsx",
          format: "xlsx",
          created_at: new Date().toISOString(),
          download_url: "/api/sessions/abc/artifacts/artifact-1",
        },
      ]}
      onReset={() => undefined}
    />,
  );

  expect(screen.getByRole("link", { name: /agent_export.xlsx/i })).toBeInTheDocument();
});
