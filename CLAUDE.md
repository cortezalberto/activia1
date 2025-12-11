# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI-Native MVP for teaching-learning programming with generative AI. Doctoral thesis project implementing **process-based evaluation** (not product-based) with N4-level cognitive traceability.

**Tech Stack**: Python 3.11+/FastAPI backend, React 18+/TypeScript/Vite frontend, PostgreSQL, Redis, Ollama/Phi-3 for LLM.

**Key Concept**: The system evaluates HOW students solve problems (cognitive process), not just the final code output. This is achieved through 6 AI agents and N4-level cognitive traceability.

## Common Commands

### Docker (Recommended)
```bash
docker-compose up -d                    # Start full stack
docker-compose logs -f ollama           # Watch Phi-3 download (~2GB first time)
docker-compose logs -f api              # View API logs
docker-compose ps                       # Check service status
docker-compose down                     # Stop services
```

### Backend Testing
```bash
pytest tests/ -v --cov=backend                    # All tests with coverage (70% min required)
pytest tests/ -v -m "unit"                        # Unit tests only
pytest tests/ -v -m "integration"                 # Integration tests
pytest tests/test_agents.py -v                    # Single file
pytest tests/test_agents.py::test_tutor_mode -v   # Single test function
pytest -k "test_tutor" -v                         # Pattern matching
```

Markers: `unit`, `integration`, `cognitive`, `agents`, `models`, `gateway`

### Frontend
```bash
cd frontEnd
npm install && npm run dev              # Dev server (port 3000)
npm run build                           # Production build
npm run lint                            # ESLint
npm run type-check                      # TypeScript check
npm test                                # Vitest tests
```

### Make Commands (WSL/Git Bash on Windows)
```bash
make dev                    # Start full stack
make test                   # All tests with coverage
make lint                   # pylint + flake8
make format                 # black formatting
make health-check           # Verify all services
make generate-secrets       # Generate JWT_SECRET_KEY
```

## Architecture

### Request Flow
```
Client → FastAPI Router → AIGateway (STATELESS) → CRPE → Governance Agent
    → Target Agent → LLM Provider → Response Generator → TC-N4 Traceability
    → Risk Analyzer → Repositories (PostgreSQL) → Response
```

### 6 AI Agents (`backend/agents/`)
| Agent | File | Purpose |
|-------|------|---------|
| T-IA-Cog | `tutor.py` | Cognitive Tutor (4 modes: Socratic, Explicative, Guided, Metacognitive) |
| E-IA-Proc | `evaluator.py` | Process Evaluator |
| S-IA-X | `simulators.py` | Professional Role Simulators (6 roles) |
| AR-IA | `risk_analyst.py` | Risk Analyst (5 dimensions) |
| GOV-IA | `governance.py` | Governance & Delegation |
| TC-N4 | `traceability.py` | N4-level Traceability |

### Session Modes (AgentMode)
Defined in `backend/core/cognitive_engine.py`:
- `TUTOR` - T-IA-Cog: Cognitive tutor with 4 pedagogical modes
- `SIMULATOR` - S-IA-X: Professional role simulators (requires `simulator_type`)
- `EVALUATOR` - E-IA-Proc: Process evaluation
- `RISK_ANALYST` - AR-IA: Risk analysis
- `GOVERNANCE` - GOV-IA: Governance and delegation
- `PRACTICE` - Free practice mode (minimal AI assistance)

### Key Files
| Component | Path |
|-----------|------|
| AI Gateway (orchestrator) | `backend/core/ai_gateway.py` |
| Cognitive Engine (CRPE) | `backend/core/cognitive_engine.py` |
| LLM Factory | `backend/llm/factory.py` |
| ORM Models | `backend/database/models.py` |
| Repositories | `backend/database/repositories.py` |
| API Main | `backend/api/main.py` |
| API Routers | `backend/api/routers/` |
| Pydantic Schemas | `backend/api/schemas/` |
| Frontend API Services | `frontEnd/src/services/api/` |
| Frontend Types | `frontEnd/src/types/api.types.ts` |

## Critical Rules

### ORM vs Pydantic Field Mappings
```python
# SQLAlchemy reserved words - use these mappings:
db_trace.trace_metadata   # ORM model uses trace_metadata
trace.metadata            # Domain model (Pydantic) uses metadata

# Timestamp mapping:
# ORM uses: created_at, updated_at
# Domain/API uses: timestamp

# Enum storage - always lowercase strings in DB:
session.status = "active"        # NOT "ACTIVE"
risk.risk_level = "critical"     # NOT "CRITICAL"
```

### Required Fields
```python
# CognitiveTrace ALWAYS needs session_id
CognitiveTrace(session_id="...", student_id="...", ...)

# Risk ALWAYS needs dimension AND session_id
Risk(session_id="...", dimension=RiskDimension.COGNITIVE, ...)

# Sessions with mode=SIMULATOR need simulator_type
# V1: product_owner, scrum_master, tech_interviewer, incident_responder, client, devsecops
# V2: senior_dev, qa_engineer, security_auditor, tech_lead, demanding_client
```

### Frontend-Backend Type Alignment
```typescript
// InteractionCreate - MUST use 'prompt' not 'student_input'
const interaction = { session_id: "...", prompt: "user message", context: {} };

// Risk interface - field is 'resolved' NOT 'is_resolved'
interface Risk { resolved: boolean; }

// EvaluationDimension - use 'name' for dimension identifier
interface EvaluationDimension {
  name: string;       // Dimension name
  dimension?: string; // LEGACY: deprecated alias
}
```

### AIGateway is STATELESS
- All state persists to PostgreSQL via repositories
- No in-memory sessions/traces/risks
- Supports horizontal scaling

### LLM Provider Methods are ASYNC
```python
response = await provider.generate(messages, temperature=0.7)  # CORRECT
response = provider.generate(messages)  # WRONG - missing await
```

### Thread Safety (Required for Singletons)
```python
_instance = None
_lock = threading.Lock()

def get_instance():
    global _instance
    if _instance is None:
        with _lock:
            if _instance is None:
                _instance = create_instance()
    return _instance
```

### Batch Loading for N+1 Prevention
```python
# CORRECT - single query for all sessions
traces_by_session = trace_repo.get_by_session_ids(session_ids)

# INCORRECT - N+1 queries
for session_id in session_ids:
    traces = trace_repo.get_by_session(session_id)  # DON'T loop
```

## Frontend-Backend Integration

### Key Route Mappings
| Frontend Service | Backend Route |
|-----------------|---------------|
| Git traces | `/git/session/{id}` |
| Evaluations | `/risks/evaluation/session/{id}` |
| Teacher tools | `/teacher/students/compare` |
| Simulators | `POST /simulators/interact` |
| Auth login | `POST /auth/login` (JSON: email + password) |
| Cognitive path | `/cognitive-path/{session_id}` |

### Enum Values
```typescript
// Lowercase (match backend):
SessionStatus: 'active' | 'completed' | 'paused' | 'aborted'
RiskLevel: 'low' | 'medium' | 'high' | 'critical' | 'info'
TraceLevel: 'n1_superficial' | 'n2_tecnico' | 'n3_interaccional' | 'n4_cognitivo'
SimulatorType: 'product_owner' | 'scrum_master' | 'tech_interviewer' | 'incident_responder' | 'client' | 'devsecops'

// UPPERCASE exceptions:
CognitiveIntent: 'UNDERSTANDING' | 'EXPLORATION' | 'PLANNING' | 'IMPLEMENTATION' | 'DEBUGGING' | 'VALIDATION' | 'REFLECTION'
ActivityDifficulty: 'INICIAL' | 'INTERMEDIO' | 'AVANZADO'
```

### Response Wrapper
All API responses use: `{ success: boolean, data: T, message?: string }`

### Frontend Services (use modular, NOT legacy)
```typescript
// CORRECT
import { sessionsService, authService } from '../services/api';

// DEPRECATED - api.legacy.ts will be removed
import api from '../services/api.legacy';  // DON'T USE
```

Available: `authService`, `sessionsService`, `interactionsService`, `simulatorsService`, `tracesService`, `risksService`, `evaluationsService`, `healthService`, `cognitivePathService`, `activitiesService`, `adminService`

## LLM Provider Usage

```python
from backend.llm import LLMProviderFactory

# Create from environment (recommended)
provider = LLMProviderFactory.create_from_env()

# Or create specific provider
provider = LLMProviderFactory.create("ollama", {
    "base_url": "http://localhost:11434",
    "model": "phi3"
})

# Generate response (async)
response = await provider.generate(messages, temperature=0.7)
```

Available providers: `mock` (testing), `ollama` (local LLM), `openai` (GPT-4)

## Environment Configuration

Key `.env` variables:
- `LLM_PROVIDER`: `ollama` | `mock` | `openai`
- `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `OLLAMA_TEMPERATURE`
- `DATABASE_URL`, `REDIS_URL`
- `JWT_SECRET_KEY` (generate with `make generate-secrets`)
- `ALLOWED_ORIGINS`: Include `http://localhost:3000` for frontend

## N4 Traceability Levels

| Level | Name | What it Captures |
|-------|------|------------------|
| N1 | Superficial | Files, deliveries, final code version |
| N2 | Technical | Commits, branches, automated tests |
| N3 | Interactional | Prompts, responses, retries |
| N4 | Cognitive | Intention, decisions, justifications, alternatives, risk |

## Documentation

Extended documentation in `docs/`:
- `docs/project/CLAUDE.md` - Extended guide with thesis references
- `docs/api/README_API.md` - REST API documentation
- `docs/llm/OLLAMA_QUICKSTART.md` - Ollama quick start
- `docs/guides/` - User guides (student, teacher, admin)