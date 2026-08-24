# Project: JunoAgent 3.0 — Passive Observational Imitation Learning (Shadow Learning)

## 1. Project Overview & Vision
**JunoAgent 3.0** is an intelligent Robotic Desktop Automation (RDA) & Cognitive AI agent system engineered for Windows Desktop ERP applications (e.g., .NET WinForms, WPF, Marg ERP, Tally Prime, Busy, SAP B1, Microsoft Excel, and custom in-house accounting software).

Instead of requiring manual configuration of recipes, writing selectors, or clicking UI controls, **JunoAgent uses Passive Observational Imitation Learning (Shadow Learning)**. You install the agent on a real operator's PC; the agent sits quietly in the background, watches how the human works across real data entries, and automatically learns the mapping between input documents and ERP fields.

---

## 2. System Architecture

```mermaid
flowchart TD
    subgraph Operator ["Real Operator's Desktop (Split Screen)"]
        A["Left Screen:<br/>PDF / Order / Email Scan"] 
        B["Right Screen:<br/>ERP / Excel / Accounting Software"]
    end
    subgraph ShadowAgent ["Background Shadow Learner Agent"]
        C["1. Source Perception:<br/>Continuously reads text & visual layout from PDF side"]
        D["2. Target Actuation:<br/>Captures clicks, fields & keystrokes on ERP side"]
        E["3. Real-Time Correspondence Engine:<br/>Matches: 'What the human typed in ERP came from WHERE in the PDF?'"]
    end
    subgraph Convergence ["Multi-Entry Learning Model"]
        F["Entry 1-5: Discovers initial field correlations"]
        G["Entry 6-19: Learns formatting rules (e.g. DD/MM/YYYY vs YYYY-MM-DD, tax splits, line item loops)"]
        H["Entry 20+: High Confidence Autonomous Policy Generated"]
    end
    subgraph ExecutionModes ["3-Phase Progression"]
        I["Phase 1: Silent Shadow Observer (0 Interruption)"]
        J["Phase 2: AI Co-Pilot (1-Click Assisted Approval)"]
        K["Phase 3: Full Autonomy (Self-Healing Cognitive Execution)"]
    end
    A --> C
    B --> D
    C --> E
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    H --> J
    H --> K
```

---

## 3. The 3 Core Engines

### 3.1. The Cross-Correlation Matcher (Source $\longleftrightarrow$ Target)
When the operator types into an ERP field:
1. **Invoice Number**: Operator types `"APEX-2026-8891"` $\to$ Engine finds `"APEX-2026-8891"` in the PDF header $\to$ Learns: `ERP txtBillNo = record.invoice_number`.
2. **Date Transformation**: PDF says `"15/08/2026"`, operator types `"2026-08-15"` $\to$ Engine learns: `ERP txtDate = FormatDate(PDF.Date, 'YYYY-MM-DD')`.
3. **Currency Normalization**: PDF says `"Rs. 17,110.00"`, operator types `"17110.00"` $\to$ Engine learns: `ERP txtGrandTotal = CleanCurrency(PDF.GrandTotal)`.
4. **Tax Split Recognition**: PDF tax is `"1,800.00"`, operator types `"900.00"` in CGST and SGST $\to$ Engine learns: `ERP txtCGST = CalculateTaxSplit(PDF.Tax, 0.5)`.
5. **Fuzzy OCR Tolerance**: Tolerates minor OCR/scan anomalies with $> 0.80$ Levenshtein ratio.

### 3.2. Multi-Session Pattern Convergence
- **Entries 1–5 (Discovery Phase)**: Initial pattern hypothesis and field identification.
- **Entries 6–19 (Refinement Phase)**: Confirms mandatory vs. optional fields, date/number formatting rules, and repeating line-item row loop structures.
- **Entries 20+ (Production Autonomous Policy)**: High-confidence policy compiled with 1-click execution ready.

### 3.3. 3-Phase Progression Model
1. **Phase 1: Shadow Observer**: Silent background daemon running in Windows system tray with zero operator lag or interruption.
2. **Phase 2: AI Co-Pilot**: Interactive 1-click assisted auto-fill with visual confidence breakdown for operator verification.
3. **Phase 3: Full Autonomy**: Goal-directed cognitive agent that senses screen state in real-time, heals from user interruptions or drift, and posts entries to the ledger.

---

## 4. Directory Structure & File Map

```
JunoAgent3.0/
├── juno_core/                   # Python Core Engine & Automation Backend
│   ├── config.py                # System settings & directory configuration
│   ├── main.py                  # FastAPI server with WebSocket live stream & REST endpoints
│   ├── models/                  # Pydantic schemas
│   │   ├── document.py          # InvoiceSchema, LineItem, VendorInfo, TaxBreakdown
│   │   ├── recipe.py            # ERPRecipe, RecipeStep, ElementSelector, ActionType
│   │   └── execution.py         # IngestedDocument, ExecutionRun, StepExecutionResult
│   ├── shadow/                  # Passive Observational Imitation Learning Core
│   │   ├── shadow_learner.py    # Background split-screen observation daemon
│   │   ├── correlation_engine.py# Source <-> Target Cross-Correlation Engine
│   │   ├── policy_synthesizer.py# Multi-session statistical convergence & policy compiler
│   │   └── tray_app.py          # Windows System Tray desktop application
│   ├── agent/                   # Autonomous & Co-Pilot Agents
│   │   ├── copilot_agent.py     # Phase 2 1-Click Assisted Auto-Fill engine
│   │   ├── autonomous_agent.py  # Phase 3 Full cognitive agent with self-healing
│   │   └── agent_memory.py      # Runtime adaptation store & mistake logger
│   ├── extractor/               # Multimodal Document AI Engine (Ollama Local LLMs)
│   │   ├── ollama_client.py     # Local Ollama client (qwen2.5-vl, llama3.3)
│   │   ├── pdf_parser.py        # PyMuPDF parser & high-res image renderer
│   │   ├── excel_parser.py      # Pandas & OpenPyXL parser
│   │   ├── docx_parser.py       # Python-docx parser
│   │   └── document_engine.py   # Multi-format extractor with math normalization
│   ├── automation/              # Windows UI Automation Engine
│   │   ├── win_driver.py        # UIA window focus, attachment, bring-to-front
│   │   ├── element_finder.py    # Robust UIA control search
│   │   ├── actions.py           # Atomic typing, clicking, grid population, atomic paste
│   │   └── executor.py          # Step-by-step parameterized recipe executor
│   ├── ingestion/               # Gmail Ingestion Gateway
│   │   └── gmail_client.py      # IMAP attachment downloader & deduplicator
│   └── database/                # SQLite Storage
│       └── db.py                # Async database operations for queue, recipes, shadow logs
├── juno_mock_erp/               # Standalone .NET 9 WinForms Mock ERP Application
│   ├── JunoMockERP.csproj
│   ├── Program.cs
│   └── MainForm.cs              # Full mock ERP purchase form for end-to-end verification
├── juno_app/                    # Desktop Control Center UI (React 18 + Vite + TailwindCSS)
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.tsx       # Top bar with Shadow Observer live badge & power toggles
│   │   │   ├── QueueStation.tsx # Inbox & document ingestion queue
│   │   │   ├── ReviewStation.tsx# Review Station with Co-Pilot 1-Click & Autonomous buttons
│   │   │   ├── TrainingStudio.tsx# Shadow Learning Studio (Live Monitor, Convergence, Sandbox)
│   │   │   ├── LiveExecutionModal.tsx # Real-time execution log terminal
│   │   │   └── SettingsModal.tsx # Ollama model management & configuration
│   │   ├── types.ts             # TypeScript definitions
│   │   └── App.tsx              # Main application shell with WebSocket client
├── scripts/
│   ├── test_shadow_learning.py  # Unit tests for Correlation, Convergence, & Co-Pilot
│   ├── generate_sample_invoices.py # Sample PDF/CSV test invoices generator
│   └── test_extraction_and_mock.py # End-to-end test against Mock ERP
├── start_juno.bat               # One-click full suite launcher
├── start_shadow_agent.bat       # One-click standalone Shadow Observer launcher
├── run_shadow_agent.py          # Python entrypoint for System Tray Shadow Learner
├── run_backend.py               # Python entrypoint for FastAPI backend
└── requirements.txt             # Python backend dependencies
```

---

## 5. How to Run

### Standalone Shadow Learner (Operator PC)
Double-click `start_shadow_agent.bat` or run:
```powershell
.\.venv\Scripts\python.exe run_shadow_agent.py
```
*(Runs silently in the Windows Taskbar System Tray, watching data entry and compiling policies!)*

### Full Control Center (FastAPI + React UI)
Double-click `start_juno.bat` or run:
```powershell
# 1. Backend
.\.venv\Scripts\python.exe run_backend.py

# 2. Frontend
cd juno_app
npm run dev
```

### Self-Test Suite
```powershell
.\.venv\Scripts\python.exe scripts\test_shadow_learning.py
```
