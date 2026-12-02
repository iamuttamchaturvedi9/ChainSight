# ChainSight — AI-Powered Supply Chain Intelligence


<img width="1280" height="720" alt="1794779978646" src="https://github.com/user-attachments/assets/dff2ba88-7c9a-4ee3-ac1e-cfe6c34c2bf5" />


> **An AI-assisted supply-chain investigation platform that combines operational data, company knowledge and human-governed recovery recommendations.**

ChainSight is a portfolio project built around a practical supply-chain scenario: a supplier shipment is delayed, potentially affecting component availability, production orders and revenue commitments. The platform brings together a .NET business application, SQLite, Model Context Protocol (MCP), local Retrieval-Augmented Generation (RAG), Python and LangGraph to assemble an evidence-based investigation.

The project is being developed incrementally. The current implementation supports shipment-impact retrieval, local document ingestion and semantic search, MCP-to-Python integration, an OpenAI tool-calling agent, and a local LangGraph investigation workflow. More advanced specialist-agent behaviour, approval integration, expanded document support and cloud deployment remain on the roadmap.

---

## Contents

- [Why ChainSight?](#why-chainsight)
- [Business scenario](#business-scenario)
- [Architecture at a glance](#architecture-at-a-glance)
- [Investigation flow](#investigation-flow)
- [Technology stack](#technology-stack)
- [Current capabilities](#current-capabilities)
- [Repository structure](#repository-structure)
- [Run locally](#run-locally)
- [Local RAG workflow](#local-rag-workflow)
- [LangGraph workflow](#langgraph-workflow)
- [API usage and cost control](#api-usage-and-cost-control)
- [Data and governance principles](#data-and-governance-principles)
- [Roadmap](#roadmap)
- [Troubleshooting](#troubleshooting)

---

## Why ChainSight?

Supply-chain disruptions are rarely isolated events. A delayed shipment can affect inventory buffers, production schedules, customer commitments and financial exposure. Teams often need to bring together information from operational systems and internal documents before they can decide what to do.

ChainSight demonstrates how these information sources can be connected:

| Information source | What it contributes |
|---|---|
| **Operational system** | Shipment status and calculated impact exposed through .NET services and MCP tools |
| **SQLite database** | Local supply-chain demo data used by the .NET application |
| **Company documents** | Recovery guidance and policies indexed in a local ChromaDB vector store |
| **AI model** | Optional natural-language interpretation of retrieved business evidence |
| **Human decision-maker** | Reviews recommendations and retains responsibility for operational approval |

## Business scenario

A supplier shipment containing a **servo motor assembly** is delayed. The current demo data for shipment `DHL-7842-991` reports:

| Measure | Demo value |
|---|---:|
| Delay | 5 days |
| Affected production orders | 2 |
| Available stock | 36 units |
| Safety-stock target | 60 units |
| Gap to safety stock | 24 units |
| Revenue at risk | 110,000 (currency not specified in the source data) |
| Estimated expedite cost | 3,550 (currency not specified in the source data) |
| Potential avoided exposure | 38,500 (illustrative estimate) |

**Important interpretation:** the 24-unit figure is a gap to the safety-stock target. It does not, by itself, prove a physical stockout or establish that production orders will be missed. Revenue at risk is exposure, not confirmed loss. The expedite cost and potential avoided exposure are demo estimates, not supplier quotations or guaranteed savings.

The intended investigation checks actual order requirements, timing, available and allocated inventory, alternate supply and recovery options before presenting a recommendation for human review.

---

## Architecture at a glance

The .NET application remains the owner of the business data and deterministic business calculations. Python coordinates MCP calls and document retrieval. The OpenAI API is optional and is called only when a live-AI command is explicitly selected.

```mermaid
flowchart TB
    U[Supply-chain user] --> UI[Blazor Server UI]
    UI --> APP[.NET 8 application]
    APP --> SVC[Business services / analytics]
    SVC --> DB[(SQLite database)]
    APP <-->|MCP over HTTP| PY[Python AI service]
    PY --> MCP[MCP client]
    MCP <-->|Tool calls| APP
    PY --> RAG[RAG retrieval]
    RAG --> EMB[Local Sentence Transformers embeddings]
    RAG <--> VDB[(ChromaDB local vector store)]
    DOCS[Supply-chain documents] --> ING[Document ingestion and chunking]
    ING --> EMB
    ING --> VDB
    PY -. Explicit live-AI mode only .-> LLM[OpenAI Responses API]
    LLM -. Analysis text .-> PY
    PY --> OUT[Investigation evidence / recommendation]
    OUT --> UI
```

### Architecture responsibilities

- **Blazor Server:** user interface for the supply-chain application.
- **.NET 8:** business services, analytics, data access and MCP server endpoint.
- **SQLite:** local persistence for the current development and demo setup.
- **MCP:** exposes selected business capabilities to the Python service through tools.
- **Python:** coordinates tool calls, RAG retrieval and AI analysis.
- **Sentence Transformers:** creates embeddings locally; no OpenAI embedding API is needed for the current RAG pipeline.
- **ChromaDB:** stores document chunks, embeddings and source metadata locally.
- **OpenAI API:** optional language-model analysis; it is not required for local MCP, ingestion, retrieval or deterministic workflow tests.
- **Human approval:** remains outside the authority of the AI. The current design does not allow an agent to commit purchases or logistics actions.

## Investigation flow

The investigation combines two complementary types of evidence:

1. **MCP operational evidence** — data retrieved from the .NET application, such as shipment impact.
2. **RAG knowledge evidence** — relevant sections retrieved from internal playbooks, policies and other indexed documents.

```mermaid
flowchart TD
    Q[Question about a delayed shipment] --> M[MCP: retrieve shipment impact]
    Q --> R[RAG: retrieve relevant knowledge]
    M --> C[Combine operational facts and document evidence]
    R --> C
    C --> A{Execution mode}
    A -->|Local mode| L[Display evidence and deterministic analysis]
    A -->|Explicit live-AI mode| AI[OpenAI generates a written analysis]
    AI --> H[Human reviews recommendation]
    L --> H
    H --> D[Planner / manager makes the decision]
```

### LangGraph investigation workflow

The current LangGraph workflow retrieves shipment information and then runs four domain-oriented branches. These branches are presently **deterministic analysis nodes**, not four independent LLM agents.

```mermaid
flowchart TD
    START([Start]) --> SH[Shipment node: MCP retrieval]
    SH --> INV[Inventory analysis]
    SH --> PROD[Production analysis]
    SH --> FIN[Financial analysis]
    SH --> KNOW[Knowledge node: RAG retrieval]
    INV --> SUP[Supervisor: consolidate results]
    PROD --> SUP
    FIN --> SUP
    KNOW --> SUP
    SUP --> END([Investigation context])
```

This design is deliberately incremental. It validates data retrieval, state passing, branch execution and consolidation before adding LLM-driven routing and specialist-agent behaviour.

---

## Technology stack

| Area | Technology |
|---|---|
| Backend and business logic | .NET 8 / C# |
| User interface | Blazor Server |
| Data access | Entity Framework Core |
| Local database | SQLite |
| Tool interoperability | Model Context Protocol (MCP) with HTTP transport |
| AI service | Python 3.12+ (tested in the current development environment with Python 3.12) |
| MCP client | Official Python MCP SDK (`mcp`) |
| LLM integration | OpenAI Python SDK and Responses API |
| RAG embeddings | Sentence Transformers (`all-MiniLM-L6-v2`) |
| Vector database | ChromaDB |
| Workflow orchestration | LangGraph |

---

## Current capabilities

The following reflects the implementation reached so far. The status of newly proposed inventory and production MCP tools should be updated only after they have been built and tested in the local environment.

| Capability | Current status |
|---|---|
| .NET 8 + Blazor application | Working locally |
| SQLite and EF Core | Working locally |
| Shipment-impact business calculation | Working locally |
| MCP server endpoint and `get_shipment_impact` tool | Tested with MCP Inspector |
| Python MCP client | Tested against the local .NET MCP server |
| OpenAI tool-calling agent | Successfully executed |
| Markdown/text document ingestion | Working locally |
| Local embeddings and ChromaDB storage | Working locally |
| Semantic retrieval with source metadata | Working locally |
| MCP + RAG investigation context | Working locally |
| LangGraph workflow | Working locally; deterministic nodes and parallel branches |
| Optional live-AI RAG analysis | Successfully executed; use only when explicitly requested |
| Dedicated LLM specialist agents and LLM supervisor | Planned |
| Full Blazor AI investigation and approval experience | Planned / in progress |
| Azure deployment | Not yet implemented |

---

## Repository structure

The structure below shows the current project areas and the intended locations for the next development phases. Some folders and modules are roadmap items and may not exist yet.

```text
ChainSight/
├── SupplyChainIntelligencePlatform/       # .NET 8 + Blazor application
│   ├── Data/                              # EF Core DbContext and demo seed data
│   ├── Models/                            # Supply-chain entities
│   ├── Pages/                             # Blazor pages
│   ├── Services/                          # Business logic and MCP tools
│   ├── wwwroot/                           # Static web assets
│   ├── Program.cs                         # Application configuration / endpoints
│   └── SupplyChainIntelligencePlatform.csproj
│
├── ai-service/                            # Python AI and orchestration service
│   ├── app/
│   │   ├── agents/                        # Shipment and future specialist agents
│   │   ├── graph/                         # LangGraph workflows
│   │   ├── mcp/                           # Python MCP client
│   │   └── rag/                           # Ingestion, chunking and retrieval
│   ├── chroma_data/                       # Generated local vector database (ignored by Git)
│   ├── .env                               # Local secrets/configuration (ignored by Git)
│   ├── .venv/                             # Python virtual environment (ignored by Git)
│   └── requirements.txt                   # Recommended dependency manifest
│
├── documents/                             # Source documents for local RAG
│   ├── supplier-contracts/
│   ├── inventory-policies/
│   ├── logistics-guidelines/
│   └── recovery-playbooks/
│
├── infrastructure/                        # Future deployment definitions
├── tests/                                 # Automated tests (to be expanded)
├── .gitignore
└── README.md
```

**Generated/local data should not be committed:** `.venv/`, `chroma_data/`, Python caches, `.env`, build outputs and local SQLite database files. Source documents should be committed only when they are safe to share and you have the right to publish them.

---

## Run locally

### Prerequisites

- .NET 8 SDK
- Python 3.12 or a compatible version supported by the installed dependencies
- Git
- Internet access for the first download of Python packages and the local embedding model
- An OpenAI API key only for live-AI analysis; local MCP and RAG tests do not require one

### 1. Start the .NET application

Open a terminal at the repository root:

```powershell
cd SupplyChainIntelligencePlatform
dotnet restore
dotnet build
dotnet run --urls "http://localhost:5000"
```

The application exposes the local health endpoint:

```powershell
Invoke-RestMethod http://localhost:5000/health
```

Expected response:

```text
status
------
Healthy
```

The MCP endpoint is available at:

```text
http://localhost:5000/mcp
```

The MCP endpoint is a protocol endpoint, not a normal web page to browse directly. Use an MCP client or MCP Inspector to discover and invoke tools.

### 2. Set up the Python environment

Open a second terminal at the repository root:

```powershell
cd ai-service
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

Install the packages used by the current implementation:

```powershell
pip install mcp openai python-dotenv sentence-transformers chromadb langgraph langchain-core
```

If PowerShell blocks activation in the current terminal session, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Configure local environment variables (optional for local-only work)

Create `ai-service/.env` for live-AI use:

```dotenv
OPENAI_API_KEY=replace_with_your_api_key
OPENAI_MODEL=gpt-6.2-astra
MCP_SERVER_URL=http://localhost:5000/mcp
```

Use a valid model available to your API project. The model name above reflects the current development configuration; change it if your API project uses a different supported model.

Keep `.env` out of Git. Do not paste API keys into source code, screenshots, issue trackers or public repositories. ChatGPT subscriptions and API billing are separate. Disable automatic recharge and configure an appropriate API spending limit if you want tighter cost control.

For local MCP/RAG/LangGraph tests, an API key is not required.

### 4. Test the Python MCP connection

With the .NET application still running, use the `ai-service` terminal:

```powershell
python mcp_test.py
```

The current test should discover `get_shipment_impact` and retrieve the impact for shipment ID `1`.

### 5. Ingest local RAG documents

Supported formats in the current ingestion script are Markdown (`.md`) and plain text (`.txt`). Add approved sample or project documents under `documents/`, then run:

```powershell
python -m app.rag.ingestion
```

The first run downloads the `sentence-transformers/all-MiniLM-L6-v2` model. Embeddings are generated locally and stored in `ai-service/chroma_data/`.

### 6. Search indexed documents

```powershell
python -m app.rag.retrieval
```

Search with a custom question:

```powershell
python -m app.rag.retrieval --query "What approvals are required before expediting?" --top-k 5
```

### 7. Run the local LangGraph investigation

```powershell
python -m app.graph.workflow
```

This retrieves shipment information through MCP, searches ChromaDB and consolidates the current deterministic analysis branches. It does **not** call OpenAI.

### 8. Run live-AI analysis only when you choose

The RAG-powered agent supports a local default mode and an explicit live-AI option:

```powershell
# Local MCP + RAG evidence only; no OpenAI API call
python -m app.agents.shipment_rag_agent

# Explicitly request OpenAI-generated analysis; API usage applies
python -m app.agents.shipment_rag_agent --live-ai
```

You can supply a question:

```powershell
python -m app.agents.shipment_rag_agent --question "What approvals are required before expediting?" --live-ai
```

The original single-tool agent can also be run with:

```powershell
python agent.py
```

That command makes an OpenAI API request. Run it only when you intend to use API credits.

---

## Local RAG workflow

The current RAG pipeline is designed to work locally:

1. Read `.md` and `.txt` files from `documents/`.
2. Split the document text into overlapping, word-safe chunks.
3. Generate embeddings with Sentence Transformers on the local machine.
4. Store chunk text, embeddings and source metadata in ChromaDB.
5. Embed a user query and retrieve the most similar chunks.
6. Pass the retrieved text to an AI model only when live-AI mode is explicitly enabled.

```mermaid
flowchart LR
    D[Markdown / text files] --> I[Ingestion]
    I --> CH[Word-safe chunking]
    CH --> E[Local Sentence Transformers]
    E --> V[(ChromaDB)]
    Q[User question] --> QE[Local query embedding]
    QE --> V
    V --> R[Top matching chunks + source metadata]
    R --> C[Investigation context]
    C -. Optional .-> L[OpenAI analysis]
```

The current sample playbook is a demonstration document, not a verified company policy. Only index documents that are approved for the intended environment and use.

---

## API usage and cost control

ChainSight separates local execution from optional model calls.

| Command / activity | OpenAI API usage |
|---|---|
| Start .NET / Blazor | No |
| Read or write local SQLite data | No |
| Call the local MCP server from Python | No |
| Ingest documents with Sentence Transformers | No |
| Search local ChromaDB | No |
| Run the deterministic LangGraph workflow | No |
| Run `shipment_rag_agent.py` without `--live-ai` | No |
| Run `shipment_rag_agent.py --live-ai` | Yes |
| Run `python agent.py` | Yes |

The first Sentence Transformers model download requires network access, but it does not use OpenAI API credits. Once cached, embedding and retrieval can run locally.

---

## Data and governance principles

ChainSight is designed as a decision-support system, not an autonomous procurement or logistics execution system.

- **Business calculations remain deterministic:** financial and operational figures should come from .NET business services or validated data sources, not be invented by an LLM.
- **Evidence should be traceable:** retrieved RAG content should retain source-document metadata so an analyst can inspect the supporting material.
- **Uncertainty should be visible:** revenue at risk is not necessarily a loss; safety-stock gaps are not necessarily stockouts; estimated expedite costs are not supplier quotations.
- **Currency must be explicit:** the current demo financial fields do not contain a currency field. The model must not assume EUR or USD.
- **Human approval remains mandatory:** procurement commitments, supplier changes, spending and production rescheduling require authorised human review.
- **Demo data is not production data:** validate business rules, sample figures, policies and permissions before any real operational use.

---

## Roadmap

The following items are planned or in progress; they should not be interpreted as already implemented.

### Business data and MCP

- [ ] Add and verify dedicated inventory-position MCP tool.
- [ ] Add and verify detailed affected-production-orders MCP tool.
- [ ] Add component quantities required by each production order.
- [ ] Add inventory allocation, expected consumption and inbound supply data.

### Agentic AI and LangGraph

- [ ] Convert deterministic domain branches into specialised AI agents.
- [ ] Add shipment, inventory, production, financial and recovery agents.
- [ ] Add an LLM-powered supervisor for task routing and synthesis.
- [ ] Add structured agent outputs, retries, timeouts and evaluation.
- [ ] Preserve an explicit live-AI switch and a no-API local test mode.

### RAG and knowledge management

- [ ] Add PDF and DOCX ingestion.
- [ ] Add supplier contracts, inventory policies and logistics guidelines.
- [ ] Add document versioning, re-indexing and deletion workflows.
- [ ] Evaluate retrieval quality with a test question set.
- [ ] Improve chunking, metadata filters and source citations.

### User experience and governance

- [ ] Integrate investigation results into Blazor.
- [ ] Add recovery scenario comparison and what-if simulation.
- [ ] Add approval, rejection and audit-history workflows.
- [ ] Add role-based access and secure API boundaries.
- [ ] Add observability and operational error handling.

### Quality and cloud readiness

- [ ] Add .NET and Python unit tests.
- [ ] Add MCP, RAG and end-to-end integration tests.
- [ ] Add Docker development and deployment configuration.
- [ ] Add Azure deployment, secrets management and monitoring.
- [ ] Add CI/CD with GitHub Actions.

---

## Troubleshooting

### `python` or `py` is not recognized

Use `python --version` to check whether Python is available. The Windows `py` launcher is optional; the project commands use `python`.

### `ModuleNotFoundError: No module named 'mcp'`

Activate the virtual environment from `ai-service` and install the package into that environment:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install mcp
python -m pip show mcp
```

### MCP connection fails

- Ensure the .NET app is running on `http://localhost:5000`.
- Check `http://localhost:5000/health`.
- Confirm `MCP_SERVER_URL` points to `http://localhost:5000/mcp`.
- Test the MCP tool independently with `python mcp_test.py` before running the combined workflow.

### ChromaDB collection not found or empty

Run document ingestion before retrieval:

```powershell
python -m app.rag.ingestion
```

Run commands from the `ai-service` directory so Python can resolve the `app` package and the scripts can find the repository's `documents/` folder.

### `python-dotenv could not parse statement starting at line 1`

Check `ai-service/.env`. It should contain only `NAME=value` entries. Remove Markdown fences, headings, explanatory text or `KEY: value` formatting. Do not print or share the secret value when troubleshooting.

### OpenAI `401` or `429` errors

- `401` usually means the API key is invalid, revoked or not being loaded as expected.
- `429` may indicate exhausted credits or a usage/billing limit.
- Verify API billing separately from your ChatGPT subscription.
- Local MCP, RAG and deterministic LangGraph tests do not require OpenAI credits.

---

## Project status

ChainSight is an actively developed portfolio project. It demonstrates an end-to-end local foundation for combining .NET business capabilities, MCP, local RAG and LangGraph orchestration. The roadmap is intentionally explicit about the difference between working prototype features and planned enterprise capabilities.

**Built to investigate disruptions with evidence. Designed to keep people in control of decisions.**
