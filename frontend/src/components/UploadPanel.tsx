import { FormEvent, useState } from "react";

interface UploadPanelProps {
  onUpload: (file: File) => Promise<void> | void;
  isPending: boolean;
  error?: string | null;
}

export function UploadPanel({ onUpload, isPending, error }: UploadPanelProps) {
  const [file, setFile] = useState<File | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || isPending) {
      return;
    }
    await onUpload(file);
  }

  return (
    <section className="upload-card">
      <div className="eyebrow">Local MVP</div>
      <h1>Excel/CSV Agent</h1>
      <p className="subtle">
        Upload satu file, lihat KPI dan chart awal otomatis, lalu minta agent membersihkan data,
        membuat chart tambahan, atau mengekspor hasilnya.
      </p>

      <form onSubmit={handleSubmit} className="upload-form">
        <label className="file-input">
          <span>Choose dataset</span>
          <input
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
          />
        </label>
        <button type="submit" disabled={!file || isPending}>
          {isPending ? "Uploading..." : "Upload and analyze"}
        </button>
      </form>

      {error ? <div className="inline-error">{error}</div> : null}
    </section>
  );
}
