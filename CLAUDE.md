# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AI-Native MVP for teaching-learning programming with generative AI. Doctoral thesis project implementing **process-based evaluation** (not product-based) with N4-level cognitive traceability.

**Tech Stack**: Python 3.11+/FastAPI backend, React 18+/TypeScript/Vite frontend, PostgreSQL, Redis, Ollama/Phi-3 for LLM.

**Key Concept**: The system evaluates HOW students solve problems (cognitive process), not just the final code output. This is achieved through 6 AI agents and N4-level cognitive traceability.

**Last Audit**: Cortez10 (December 2025) - Database-Backend communication consistency audit with 24 defects (ORM fields, repository methods, schema alignment).

## Quick Reference

```bash
# Start everything
docker-compose up -d

# Run backend tests
pytest tests/ -v --cov=backend

# Run frontend dev server
cd frontEnd && npm run dev

# Check API health
curl http://localhost:8000/api/v1/health

# View logs
docker-compose logs -f api
```

## Common Commands

### Docker (Recommended)
```bash
docker-compose up -d                    # Start full stack
docker-compose logs -f ollama           # Watch Phi-3 download (~2GB first time)
docker-compose logs -f api              # View API logs
docker-compose ps                       # Check service status
docker-compose down                     # Stop services

# Optional profiles (require additional env vars - see .env.example)
docker-compose --profile debug up -d      # Includes pgAdmin + Redis Commander
docker-compose --profile monitoring up -d # Includes Prometheus + Grafana
```

### Local Development (without Docker)
```bash
# Backend
pip install -r requirements.txt
python -m backend                       # Runs uvicorn on :8000
# Or: uvicorn backend.api.main:app --reload --port 8000

# Seed development data
python backend/scripts/seed_dev.py

# Run database migrations (after model changes)
python -m backend.database.migrations.add_n4_dimensions
python -m backend.database.migrations.add_cortez_audit_fixes
python -m backend.database.migrations.add_cortez1_fixes  # FKs + indexes from cortez1 audit
python -m backend.database.migrations.add_cortez3_fixes  # CASCADE DELETE + indexes from cortez3 audit
python -m backend.database.migrations.add_cortez4_fixes  # Composite indexes + GIN indexes + FK CASCADE from cortez4 audit
python -m backend.database.migrations.add_cortez5_fixes  # resolved_at column + temporal indexes from cortez5 audit
python -m backend.database.migrations.add_cortez6_fixes  # FK constraints + check constraints + sensitive field filtering from cortez6 audit
python -m backend.database.migrations.add_cortez7_fixes  # timestamp indexes + user_id type + server_default from cortez7 audit

# Rollback migrations if needed
python -m backend.database.migrations.add_cortez1_fixes rollback
python -m backend.database.migrations.add_cortez3_fixes rollback
python -m backend.database.migrations.add_cortez4_fixes rollback
python -m backend.database.migrations.add_cortez5_fixes rollback
python -m backend.database.migrations.add_cortez6_fixes rollback
python -m backend.database.migrations.add_cortez7_fixes rollback

# Verify migration status
python -m backend.database.migrations.add_cortez7_fixes verify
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

Markers: `unit`, `integration`, `cognitive`, `agents`, `models`, `gateway`, `slow`

### Frontend
```bash
cd frontEnd
npm install && npm run dev              # Dev server (Vite default port)
npm run build                           # Production build (runs tsc first)
npm run lint                            # ESLint
npm run type-check                      # TypeScript check (tsc --noEmit)
npm test                                # Vitest tests
npm run test:coverage                   # Tests with coverage
npm run e2e                             # Playwright E2E tests
```

### Make Commands (WSL/Git Bash on Windows)
```bash
make dev                    # Start full stack
make test                   # All tests with coverage
make test-unit              # Unit tests only
make test-integration       # Integration tests only
make lint                   # pylint + flake8
make format                 # black formatting
make health-check           # Verify all services
make generate-secrets       # Generate JWT_SECRET_KEY and CACHE_SALT
make db-shell               # Open PostgreSQL shell
make redis-cli              # Open Redis CLI
```

## Architecture

### Request Flow
```
Client → FastAPI Router → AIGateway (STATELESS) → CRPE → Governance Agent
    → Target Agent → LLM Provider → Response Generator → TC-N4 Traceability
    → Risk Analyzer → Repositories (PostgreSQL) → Response
```

### AI Gateway Processing (11 Phases)
```
1. Validation → 2. PII Sanitization (GOV-IA) → 3. Session Retrieval → 4. Prompt Classification (IPC)
→ 5. Governance Check → 6. Input Trace (N4) → 7. Strategy (CRPE) → 8. Agent Routing
→ 9. Response Trace (N4) → 10. Risk Analysis (AR-IA) → 11. Prometheus Metrics
```

### AI Gateway Components (C1-C6)
| Component | Name | Purpose |
|-----------|------|---------|
| C1 | LLM Motor | Connection to Ollama/Mock providers |
| C2 | IPC | Ingesta y Comprensión de Prompt (classification) |
| C3 | CRPE | Cognitive Reasoning Engine (pedagogical strategy) |
| C4 | GSR | Governance, Security & Risk (PII filtering) |
| C5 | OSM | Orchestration of Submodels (agent routing) |
| C6 | TC-N4 | Cognitive Traceability (N4 level) |

### 6 AI Agents (`backend/agents/`)
| Agent | File | Purpose |
|-------|------|---------|
| T-IA-Cog | `tutor.py` | Cognitive Tutor (4 modes: Socratic, Explicative, Guided, Metacognitive) |
| E-IA-Proc | `evaluator.py` | Process Evaluator |
| S-IA-X | `simulators.py` | Professional Role Simulators (6 roles) |
| AR-IA | `risk_analyst.py` | Risk Analyst (5 dimensions) |
| GOV-IA | `governance.py` | Governance & Delegation |
| TC-N4 | `traceability.py` | N4-level Traceability |

**Tutor subsystem files** (advanced pedagogical rules):
- `tutor_rules.py` - 4 unbreakable pedagogical rules (anti-solution, Socratic mode, explicitness, conceptual reinforcement)
- `tutor_governance.py` - Semaphore-based control (verde/amarillo/rojo states)
- `tutor_prompts.py` - Prompt templates for interventions
- `tutor_metadata.py` - N4 intervention metadata tracking
- `git_integration.py` - Git trace analysis for learning insights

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
| Frontend Types (main) | `frontEnd/src/types/index.ts` |
| Frontend Types (API) | `frontEnd/src/types/api.types.ts` |
| Transaction Manager | `backend/database/transaction.py` |
| DB Migrations | `backend/database/migrations/` |
| Tutor Schemas | `backend/api/schemas/tutor.py` |
| Prometheus Alerts | `prometheus-alerts.yml` |
| Error Utilities (Frontend) | `frontEnd/src/core/utils/error.ts` |
| Base Model (ORM) | `backend/database/base.py` |
| Cortez7 Audit | `cortez7` |
| Cortez8 Audit | `cortez8` |
| Student Profile Schemas | `backend/api/schemas/student_profile.py` |
| Simulator Tables (Sprint 6) | `interview_sessions`, `incident_simulations`, `simulator_events` |
| Governance Agent | `backend/agents/governance.py` |
| Tutor Governance Engine | `backend/agents/tutor_governance.py` |
| Tutor Rules Engine | `backend/agents/tutor_rules.py` |
| Reports Router | `backend/api/routers/reports.py` |
| Course Reports Table | `course_reports` (CourseReportDB) |
| LTI Deployments Table | `lti_deployments` (LTIDeploymentDB) |
| LTI Sessions Table | `lti_sessions` (LTISessionDB) |
| Core Security | `backend/core/security.py` |

## Critical Rules

### ORM vs Pydantic Field Mappings
```python
# SQLAlchemy reserved words - use these mappings:
db_trace.trace_metadata   # ORM model uses trace_metadata
trace.trace_metadata      # Domain model also uses trace_metadata (FIX Cortez8)

# Timestamp mapping (FIX 3.1 Cortez8):
# ORM uses: created_at, updated_at
# Pydantic domain: created_at with alias="timestamp" for backwards compatibility
# Example: created_at: datetime = Field(default_factory=datetime.now, alias="timestamp")

# Enum storage - always lowercase strings in DB:
session.status = "active"        # NOT "ACTIVE"
risk.risk_level = "critical"     # NOT "CRITICAL"
risk.dimension = "cognitive"     # NOT "COGNITIVE" (FIX Cortez8)

# Score scales (FIX 1.1-1.6 Cortez8):
evaluation.overall_score         # 0-10 scale (was 0-1, now fixed)
evaluation.dimension.score       # 0-10 scale (was 0-1, now fixed)
session_summary.overall_score    # 0-1 normalized (documented)
risk_analysis.overall_score      # 0-100 percentage (documented)
risk_dimension.score             # 0-10 scale
ai_dependency_score              # 0-1 scale (always)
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

# Specialized simulator endpoints (Sprint 6):
# POST /simulators/interview/*       - IT-IA (Tech Interviewer)
# POST /simulators/incident/*        - IR-IA (Incident Responder)
# POST /simulators/scrum/daily-standup - SM-IA (Scrum Master)
# POST /simulators/security/audit    - DSO-IA (DevSecOps)
# POST /simulators/client/*          - CX-IA (Client)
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

### Authentication Required
After cortez1 audit fixes, most endpoints require authentication:
```python
# Endpoints that require get_current_user:
# - POST/GET/PATCH/DELETE /sessions/*
# - POST /interactions
# - POST /evaluations/{session_id}/generate
# - GET /risk-analysis/{session_id}
# - POST/GET /events/*

# Endpoints that still allow public access:
# - GET /health
# - GET /health/detailed
```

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

# CORRECT - batch loading for student-activity pairs (Cortez3)
pairs = [("student1", "act1"), ("student2", "act1")]
traces_by_pair = trace_repo.get_by_student_activity_pairs(pairs)

# INCORRECT - N+1 queries
for session_id in session_ids:
    traces = trace_repo.get_by_session(session_id)  # DON'T loop
```

### Database Integrity (Cortez4)
```python
# All child tables MUST have CASCADE on session_id FK:
session_id = Column(String(36), ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)

# Use atomic updates for counters (avoid race conditions):
self.db.query(UserDB).filter(UserDB.id == user_id).update(
    {UserDB.login_count: UserDB.login_count + 1},
    synchronize_session='fetch'
)

# Use with_for_update() for concurrent updates:
session = self.db.query(SessionDB).filter(SessionDB.id == session_id).with_for_update().first()

# Always wrap repository operations with rollback:
try:
    self.db.add(entity)
    self.db.commit()
except SQLAlchemyError as e:
    self.db.rollback()
    raise
```

### Required Composite Indexes (Cortez4)
These indexes are required for common query patterns:
- `idx_risk_session_resolved` - (session_id, resolved) on risks
- `idx_risk_session_level` - (session_id, risk_level) on risks
- `idx_trace_session_level` - (session_id, trace_level) on cognitive_traces
- `idx_eval_session_created` - (session_id, created_at) on evaluations
- `idx_interaction_session_created` - (session_id, created_at) on interactions

### Eager Loading Standards
```python
# Use selectinload for collections (one-to-many):
query.options(selectinload(SessionDB.interactions))

# Use joinedload for single objects (many-to-one):
query.options(joinedload(SessionDB.user))
```

### Transaction Management for Batch Operations
```python
from backend.database.transaction import transaction

# Wrap multiple DB operations in explicit transaction
with transaction(db, "Create session with traces and risks"):
    session = SessionDB(...)
    db.add(session)  # No commit yet
    trace = CognitiveTraceDB(...)
    db.add(trace)
    # Auto-commit on success, rollback on exception
```

### UUID Validation
```python
from backend.api.schemas.common import validate_uuid_format

# Validate session_id format before DB access
session_id = validate_uuid_format(session_id, "session_id")
```

### Sensitive Field Filtering (Cortez6)
```python
# BaseModel.to_dict() automatically filters sensitive fields
user.to_dict()  # Excludes hashed_password, launch_token

# To include sensitive fields (admin use only):
user.to_dict(include_sensitive=True)

# Sensitive fields defined in BaseModel._SENSITIVE_FIELDS:
# {'hashed_password', 'launch_token'}
```

### Input Validation Constants
```python
# From backend/core/constants.py - AI Gateway validation
PROMPT_MIN_LENGTH = 10              # Minimum prompt characters
PROMPT_MAX_LENGTH = 5000            # Maximum prompt characters
CONTEXT_MAX_SIZE_BYTES = 10240      # 10KB max context size
SESSION_ID_MAX_LENGTH = 100         # Max session_id length

# Risk detection thresholds
AI_DEPENDENCY_LOW_THRESHOLD = 0.3   # 30% - no risk
AI_DEPENDENCY_MEDIUM_THRESHOLD = 0.6 # 60% - triggers MEDIUM risk
AI_DEPENDENCY_HIGH_THRESHOLD = 0.8   # 80% - triggers HIGH risk
GOVERNANCE_BLOCK_THRESHOLD = 0.9     # 90% - automatic block
```

## Frontend-Backend Integration

**API Base Path**: All routes are prefixed with `/api/v1/`

### Key Route Mappings
| Frontend Service | Backend Route |
|-----------------|---------------|
| Git traces | `/git/session/{id}` |
| Git analytics | `/git-analytics/...` |
| Risk analysis (5D) | `/risk-analysis/{session_id}` |
| Risks & evaluation | `/risks/evaluation/session/{id}` |
| Teacher tools | `/teacher/students/compare` |
| Simulators V1 | `POST /simulators/interact` |
| Simulators V2 | `POST /simulators-v2/...` |
| Auth login | `POST /auth/login` (JSON: email + password) |
| Cognitive path | `/cognitive-path/{session_id}` |
| Traceability N4 | `/traceability/{interaction_id}` |
| Reports | `/reports/...` |
| Export | `/export/...` |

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

### Frontend Services (modular pattern)
```typescript
// Use modular services from /services/api/
import { sessionsService, authService } from '../services/api';

// Core services from /core/services/
import { sessionService } from '@/core/services/SessionService';
import { interactionService } from '@/core/services/InteractionService';
```

Available API services: `authService`, `sessionsService`, `interactionsService`, `simulatorsService`, `tracesService`, `risksService`, `evaluationsService`, `healthService`, `cognitivePathService`, `activitiesService`, `adminService`, `reportsService`, `gitService`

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

Available providers: `mock` (testing), `ollama` (local LLM, recommended), `openai` (GPT-4)

## Risk Dimensions (5D)

The AR-IA agent monitors 5 risk dimensions defined in `backend/models/risk.py`:

| Dimension | Code | Risk Types |
|-----------|------|------------|
| Cognitive (RC) | `COGNITIVE` | `COGNITIVE_DELEGATION`, `SUPERFICIAL_REASONING`, `AI_DEPENDENCY`, `LACK_JUSTIFICATION`, `NO_SELF_REGULATION` |
| Ethical (RE) | `ETHICAL` | `ACADEMIC_INTEGRITY`, `UNDISCLOSED_AI_USE`, `PLAGIARISM` |
| Epistemic (REp) | `EPISTEMIC` | `CONCEPTUAL_ERROR`, `LOGICAL_FALLACY`, `UNCRITICAL_ACCEPTANCE` |
| Technical (RT) | `TECHNICAL` | `SECURITY_VULNERABILITY`, `POOR_CODE_QUALITY`, `ARCHITECTURAL_FLAW` |
| Governance (RG) | `GOVERNANCE` | `POLICY_VIOLATION`, `UNAUTHORIZED_USE`, `AUTOMATION_SUSPECTED` |

## Tutor Pedagogical Rules

The Socratic Tutor (T-IA-Cog) enforces 4 unbreakable rules in `tutor_rules.py`:

| Rule | Enum | Behavior |
|------|------|----------|
| Anti-Solution | `ANTI_SOLUCION` | Never give complete code; blocks direct solution requests |
| Socratic Mode | `MODO_SOCRATICO` | Default: ask questions, don't answer directly |
| Explicitness | `EXIGIR_EXPLICITACION` | Force students to verbalize their thinking |
| Conceptual | `REFUERZO_CONCEPTUAL` | Redirect to theory, not quick fixes |

**Intervention types** (`InterventionType`): `PREGUNTA_SOCRATICA`, `RECHAZO_PEDAGOGICO`, `PISTA_GRADUADA`, `CORRECCION_CONCEPTUAL`, `EXIGENCIA_JUSTIFICACION`, `EXIGENCIA_PSEUDOCODIGO`, `REMISION_TEORIA`

**Scaffolding levels** (`CognitiveScaffoldingLevel`): `NOVATO`, `INTERMEDIO`, `AVANZADO`

## Governance Semaphore System

The TutorGovernanceEngine (`tutor_governance.py`) uses a traffic light system for risk-based intervention:

| State | Risk Level | Behavior |
|-------|------------|----------|
| `VERDE` | Low | Normal interaction, full help available |
| `AMARILLO` | Medium | Reduced help, monitoring active, require justification |
| `ROJO` | High | Block code generation, redirect pedagogically |

**3-Phase Processing (IPC-GSR-Andamiaje):**
1. **IPC** - Ingesta y Comprension de Prompt (intent detection, autonomy estimation)
2. **GSR** - Gobernanza y Semaforo de Riesgo (risk evaluation, semaphore determination)
3. **ANDAMIAJE** - Scaffolding strategy selection (response type, help level)

**PromptIntent types**: `EXPLORACION`, `DEPURACION`, `DELEGACION`, `CLARIFICACION`, `VALIDACION`

**Compliance Status** (from GOV-IA `governance.py`):
```python
COMPLIANT   # All policies satisfied, proceed normally
WARNING     # Warnings exist, proceed with caution
VIOLATION   # Policies violated, block action + educate

# PolicyLevel hierarchy:
INSTITUTIONAL > PROGRAM > COURSE > ACTIVITY
```

**PII Sanitization patterns**: `email`, `dni`, `phone`, `credit_card` - automatically redacted before LLM processing.

## Environment Configuration

Key `.env` variables (see `.env.example` for full template):

**Required:**
- `POSTGRES_PASSWORD`, `REDIS_PASSWORD` - Database credentials
- `JWT_SECRET_KEY`, `SECRET_KEY` - Generate with `make generate-secrets`

**LLM:**
- `LLM_PROVIDER`: `ollama` | `mock` | `openai`
- `OLLAMA_BASE_URL`: `http://localhost:11434` (local) or `http://ollama:11434` (Docker)
- `OLLAMA_MODEL`: `phi3` (recommended), `llama2`, `mistral`, `codellama`
- `OLLAMA_TEMPERATURE`: `0.7` default

**Application:**
- `DATABASE_URL`, `REDIS_URL` - Connection strings
- `ALLOWED_ORIGINS`: Include frontend ports (`http://localhost:3000,http://localhost:5173`)

**Debug Profile** (docker-compose --profile debug):
- `PGADMIN_EMAIL`, `PGADMIN_PASSWORD` - pgAdmin credentials
- `REDIS_COMMANDER_USER`, `REDIS_COMMANDER_PASSWORD` - Redis Commander HTTP basic auth

**Monitoring Profile** (docker-compose --profile monitoring):
- `GRAFANA_USER`, `GRAFANA_PASSWORD` - Grafana admin credentials

## N4 Traceability Levels

| Level | Name | What it Captures |
|-------|------|------------------|
| N1 | Superficial | Files, deliveries, final code version |
| N2 | Technical | Commits, branches, automated tests |
| N3 | Interactional | Prompts, responses, retries |
| N4 | Cognitive | Intention, decisions, justifications, alternatives, risk |

## Dependency Management

```bash
# Install from requirements.txt (development)
pip install -r requirements.txt

# Install from requirements.lock (reproducible builds)
pip install -r requirements.lock
```

## Documentation

Extended documentation in `docs/`:
- `docs/project/CLAUDE.md` - Extended guide with thesis references
- `docs/api/README_API.md` - REST API documentation
- `docs/llm/OLLAMA_QUICKSTART.md` - Ollama quick start
- `docs/guides/` - User guides (student, teacher, admin)

Root-level guides:
- `GUIA_ESTUDIANTE.md` - Student guide
- `GUIA_DOCENTE.md` - Teacher/instructor guide
- `GUIA_ADMINISTRADOR.md` - Admin/deployment guide
- `GUIA_INTEGRACION_LLM.md` - LLM integration guide

## Agent Technical Documentation

Detailed agent documentation for onboarding and deep understanding:

| File | Agent | Contents |
|------|-------|----------|
| `explicatuto1.md` | T-IA-Cog (Tutor) | Internal architecture, 4 pedagogical rules, traffic light system, 6-phase pipeline, DB tables |
| `explicatuto2.md` | Multi-agent Orchestration | 10-phase flow from student question to response, RACI matrix, data flow diagrams |
| `evaluador1.md` | E-IA-Proc (Evaluator) | 7-phase evaluation pipeline, Zimmerman model, formative feedback generation, competency levels |
| `simulador.md` | S-IA-X (Simulators) | 11 professional roles (V1+V2), competency analysis, specialized endpoints (IT-IA, IR-IA), repositories |
| `apigateway.md` | AI Gateway | Central orchestrator (C1-C6), 11-phase processing flow, agent routing, PII sanitization, request validation |
| `analista.md` | AR-IA (Risk Analyst) | 5 risk dimensions (RC/RE/REp/RT/RG), 18 risk types, thresholds, DB tables (risks, risk_alerts, remediation_plans) |
| `gobernanza.md` | GOV-IA (Governance) | Institutional governance, semaphore system (VERDE/AMARILLO/ROJO), 4 unbreakable rules, PII sanitization, LTI 1.3 integration, CourseReportDB |
| `trazabilidad.md` | TC-N4 (Traceability) | 4 trace levels (N1-N4), 6 N4 dimensions (semantic, algorithmic, cognitive, interactional, ethical, process), cognitive path reconstruction, session traceability graph |

## Audit History

| Audit | Date | Issues | Key Areas | Migration |
|-------|------|--------|-----------|-----------|
| Cortez | Nov 2025 | 70+ | Risk persistence, async/await, N+1 queries, GIN indexes | `add_cortez_audit_fixes.py` |
| Cortez1 | Dec 2025 | 127 | Auth endpoints, Docker credentials, FK constraints | `add_cortez1_fixes.py` |
| Cortez2 | Dec 2025 | 156 | Frontend pages, Pydantic schemas, Prometheus alerts | - |
| Cortez3 | Dec 2025 | 114 | Rate limiting, CORS, CASCADE DELETE, batch loading | `add_cortez3_fixes.py` |
| Cortez4 | Dec 2025 | 75+ | Composite indexes, race conditions, check constraints | `add_cortez4_fixes.py` |
| Cortez5 | Dec 2025 | 38 | Temporal queries, pessimistic locking, resolved_at | `add_cortez5_fixes.py` |
| Cortez6 | Dec 2025 | 45+ | FK constraints, range constraints, sensitive fields | `add_cortez6_fixes.py` |
| Cortez7 | Dec 2025 | 38 | Enum unification, relationships, server defaults | `add_cortez7_fixes.py` |
| Cortez8 | Dec 2025 | 45 | Score scales (0-10), ORM/Pydantic consistency, N4 dimensions | - |
| Cortez10 | Dec 2025 | 24 | DB-Backend consistency, ORM fields, repository methods, schema alignment | - |

For detailed audit information, see individual audit files: `cortez`, `cortez1` through `cortez8`, `cortez10`.