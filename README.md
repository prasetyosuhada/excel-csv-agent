# Excel/CSV Agent

Local MVP untuk upload satu file Excel/CSV, mendapatkan dashboard insight otomatis, lalu chat dengan agent untuk analisis, chart tambahan, cleaning sederhana, dan ekspor hasil.

## Stack

- `frontend/`: Vite + React + TypeScript + React Query + Plotly
- `backend/`: FastAPI + pandas + LangGraph + Gemini 2.5 Flash

## Features

- Upload `.csv`, `.xlsx`, atau `.xls`
- Session per file upload, disimpan di memory dan temp directory lokal
- KPI cards, preview rows, dan chart awal otomatis
- Chat agent untuk:
  - analisis data
  - chart tambahan
  - cleaning dengan whitelist transform
  - export ke CSV/XLSX
- Health endpoint yang memberi tahu apakah Gemini key sudah terpasang
- Fallback heuristic saat API key atau dependency Gemini belum tersedia

## Project Structure

```text
excel_csv_agent/
  backend/
    app/
    tests/
    requirements.txt
  frontend/
    src/
    package.json
  .env.example
  README.md
```

## Environment

Copy `.env.example` menjadi `.env` atau set env var secara manual.

Backend membaca:

- `GOOGLE_API_KEY`
- `GEMINI_API_KEY`
- `MODEL_NAME`
- `FRONTEND_ORIGIN`
- `AGENT_TEMP_ROOT`

Frontend membaca:

- `VITE_API_BASE_URL`

## Backend Setup

```powershell
cd d:\Programming\excel_csv_agent\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Frontend Setup

Gunakan Node.js 20+.

```powershell
cd d:\Programming\excel_csv_agent\frontend
npm install
npm run dev
```

Frontend default mengarah ke `http://127.0.0.1:8000`.

## API Endpoints

- `GET /api/health`
- `POST /api/sessions`
- `GET /api/sessions/{session_id}`
- `POST /api/sessions/{session_id}/chat`
- `GET /api/sessions/{session_id}/artifacts/{artifact_id}`
- `DELETE /api/sessions/{session_id}`

## Testing

Backend:

```powershell
cd d:\Programming\excel_csv_agent\backend
pytest
```

Frontend:

```powershell
cd d:\Programming\excel_csv_agent\frontend
npm test
```

## Notes

- Agent tidak mengeksekusi kode Python bebas dari hasil LLM.
- Semua transform dibatasi ke operasi whitelist di `backend/app/services/transforms.py`.
- Jika backend restart, session dan artifact sementara akan hilang.
