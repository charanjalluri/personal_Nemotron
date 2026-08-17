# Nemotron AI Studio

Nemotron AI Studio is a premium technical developer workspace powered by **NVIDIA Nemotron-3-Super-120B**. It is designed explicitly for software engineers, offering a high-density, terminal-like console interface that lets the AI do complex reasoning over code projects, documents, and git repositories.

---

## 🚀 Key Capabilities

Nemotron AI Studio operates across four distinct modes:

1. **Chat Mode**: General technical chat with advanced coding knowledge and low latency.
2. **Document Mode (RAG)**: Context-aware document reasoning. Supports indexing PDFs, TXTs, MDs, DOCX, CSVs, and JSONs into a local FAISS vector store.
3. **Code Mode (Project Analysis)**: Comprehensive codebase analyzer.
   - Safe zip file extraction with absolute/relative path traversal protection, file limits, and size quotas.
   - Ignore lists (`node_modules`, `.git`, `.venv`, etc.) to keep indexing lightweight.
   - Interactive file browser tree & file content viewer.
   - **Active File Prioritization**: When viewing a file, analysis requests automatically feed the file context to Nemotron, enabling commands like *"Explain this file"* or *"Write unit tests for this"*.
   - Credentials filtering: automatically filters `.env`, PEM files, and secret paths from context generation.
4. **Agent Mode (Autonomous Dev Agent)**: An autonomous plan-execution loop using local project tools.
   - **Strict Browser-less Constraint**: The agent has no access to Chrome, Edge, or Puppeteer/Playwright. It runs completely offline using local directory utilities.
   - **User Approval Flow**: Any file modifications proposed by the agent must be reviewed and approved by the user before being applied to disk.
5. **Git Panel**: Built-in git status, log tracking, and diff inspector.

---

## 🛠️ Technology Stack

- **Frontend**: React 19, Vite 8, Zustand state manager, React Syntax Highlighter, CSS variable design system.
- **Backend**: FastAPI, SQLite DB (via SQLAlchemy), Pydantic settings.
- **Embeddings & Search**: SentenceTransformers (`all-MiniLM-L6-v2`), FAISS Vector Index.
- **Document Extractors**: PyMuPDF (`fitz`), Python-Docx, OpenPyXL.
- **Version Control**: GitPython.

---

## 📂 Repository Structure

```text
nemotronAI/
├── backend/                   # FastAPI Backend
│   ├── api/                   # Router endpoints (chat, projects, agent, git)
│   ├── database/              # SQLAlchemy Database Setup & Models
│   ├── services/              # Core business logic (RAG, Nemotron API client, Agent controller)
│   ├── tools/                 # Safe Agent tools (filesystem, search, git, testing)
│   └── utils/                 # Security checks, sanitization, export helpers
├── frontend/                  # React Frontend
│   ├── src/
│   │   ├── components/        # UI Panels (ProjectPanel, AgentPanel, ChatArea, GitPanel)
│   │   ├── store/             # Zustand state management (useAppStore.js)
│   │   ├── services/          # API services
│   │   └── index.css          # Design system & console styling
│   └── package.json
├── data/                      # Local sqlite databases & FAISS index storage
├── projects/                  # Extracted workspaces for Code Mode analysis
├── uploads/                   # Temporary upload directories
├── tests/                     # pytest unit suites
├── requirements.txt           # Python packages
└── app.py                     # Legacy Flask routing
```

---

## ⚙️ Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Node.js 18 or higher
- Git

### 1. Backend Setup
1. Open your terminal in the repository root.
2. Create and activate a Python virtual environment:
   ```powershell
   # Windows (PowerShell)
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure environment variables. Copy `.env.example` to `.env`:
   ```bash
   copy .env.example .env
   ```
5. Open `.env` and fill in your NVIDIA API Key:
   ```env
   NVIDIA_API_KEY=nvapi-...
   ```

### 2. Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install npm packages:
   ```bash
   npm install
   ```

---

## 🏃 Running the Application

### Start the Backend
From the project root (with your virtual environment active):
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

### Start the Frontend
From the `frontend/` folder:
```bash
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 🧪 Running Unit Tests

Backend test suites cover security safeguards, extraction limits, sensitive filters, database memory, and agent tool execution.

From the project root:
```bash
python -m pytest tests/ -v
```

---

## 🔒 Security & Safe Execution Rules

- **Path Traversal Protection**: All file reads, writes, and list tools are strictly scoped inside the project path using canonical resolution validation.
- **Resource Constraints**:
  - Maximum ZIP file upload size: 100MB.
  - Maximum uncompressed ZIP extraction: 200MB.
  - Maximum files per ZIP: 2000.
  - Maximum file read limit: 100KB per tool call.
- **Credential Safe**: Automations never automatically index `.env` variables, cert keys, or passwords.
- **Agent Command Safety**: Spawning commands are strictly limited to testing runners (`pytest`, `unittest`). Destructive terminal parameters or operations outside the workspace are blocked.
