# Industrial Statutory Approval & Compliance Intelligence Platform

A full-stack, single-window statutory regulatory clearance and compliance intelligence portal with deterministic rule evaluation, automated document analysis (IDP), real-time SLA tracking, prototype delay-risk predictions, and recurring compliance management.

---

## Architecture & Tech Stack

- **Backend**: FastAPI, Async SQLAlchemy, SQLite, PyMuPDF, Pydantic v2, Python 3.13
- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS v3, Lucide React
- **Testing**: Pytest, Async HTTPX (47 automated tests)

---

## 6-Stage End-to-End User Journey

1. **Business Profile**: Configure enterprise parameters (Industry, Location, Investment, Activity, Scale, Operational Stage).
2. **AI Approval Intelligence**: Evaluate deterministic regulatory rules to identify applicable statutory approvals, authorities, and critical prerequisite dependency graphs.
3. **Customised Checklist**: Dynamically generate grouped document requirements with status indicators and mandatory flags.
4. **Intelligent Document Validation (IDP)**: Upload statutory certificates/reports for metadata extraction and 5-point deterministic validation.
5. **Application Tracking & SLA Monitoring**: Real-time statutory SLA countdown (On Time, Approaching, Breached), workflow stage progression, queries, inspections, and AI delay risk predictions with contributing factor explanations.
6. **Compliance & Renewals Management**: Track statutory validity periods, recurring renewal deadlines, and inspection schedules.

---

## Running Locally

### Quick Start (Auto-kill Occupied Ports & Rerun)

- **PowerShell (Root)**:
  ```powershell
  .\start.ps1           # Kills ports 8000 & 5173, starts both Backend & Frontend in separate windows
  .\start.ps1 backend   # Kills port 8000 and restarts Backend in current terminal
  .\start.ps1 frontend  # Kills port 5173 and restarts Frontend in current terminal
  ```
- **Batch / Double-click (Root)**:
  - Double-click or run `start.bat` from terminal.
- **Frontend only**:
  ```bash
  cd frontend
  npm start             # or: npm run dev:clean / .\start.ps1 / start.bat
  ```

---

### Manual Setup & Execution

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # On Windows
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation will be available at `http://127.0.0.1:8000/docs`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```
Frontend Web Portal will be available at `http://127.0.0.1:5173`.

### 3. Automated Test Suite

```bash
cd backend
pytest -v
```
