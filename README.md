# Tech Interview Bot - Milla Car Financing Agent

> An intelligent WhatsApp chatbot powered by LLMs (LangChain + LangGraph) that helps users explore car options and calculate financing plans. Built with FastAPI, containerized with Docker, and designed for scalable cloud deployment.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features & Functionalities](#features--functionalities)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
  - [Setup with Docker (Recommended)](#setup-with-docker-recommended)
  - [Setup without Docker (Local Development)](#setup-without-docker-local-development)
- [Configuration](#configuration)
- [API Endpoints](#api-endpoints)
- [Development](#development)
- [Production Strategy](#production-strategy)
- [Performance Evaluation](#performance-evaluation)
- [Testing Strategy](#testing-strategy)
- [Roadmap](#roadmap)

---

## Overview

**Milla** is an AI-powered car financing chatbot integrated with WhatsApp via Twilio. It uses:
- **LLMs** (OpenAI/Gemini) for natural language understanding
- **LangChain + LangGraph** for agentic workflows
- **FastAPI** for the HTTP server
- **Pydantic** for data validation
- **pandas + BeautifulSoup4** for data processing

The bot can:
1. **Search a car catalog** based on user preferences (price, mileage, brand, features)
2. **Calculate financing options** for selected vehicles
3. **Answer general questions** about Kavak's services
4. **Filter out-of-scope queries** with a guardrail tool

---

## Architecture

### High-Level Flow

```
User (WhatsApp)
    ↓
Twilio (Webhook)
    ↓
FastAPI Server (main.py)
    ↓
Chat Router (/chat/whatsapp)
    ↓
MillaAgent (LangGraph-based)
    ├── LLM Model (OpenAI/Gemini)
    ├── Tools
    │   ├── consultar_catalogo (search cars)
    │   ├── calcular_financiamiento (financing calc)
    │   ├── responder_info_kavak (general Q&A)
    │   └── fuera_de_alcance (scope filter)
    ├── Checkpointer (InMemorySaver → Session State)
    └── Store (InMemoryStore → Conversation Memory)
    ↓
TwiML Response
    ↓
User (WhatsApp)
```

### Directory Structure

```
tech-interview-bot/
├── main.py                          # FastAPI app entry point
├── pyproject.toml                   # Project dependencies & metadata
├── compose.yml                      # Docker Compose configuration
├── DOCKERFILE                       # Multi-stage container build
│
├── backend/
│   ├── __init__.py
│   ├── core/                        # Core configurations & utilities
│   │   ├── config.py               # Settings management (pydantic-settings)
│   │   ├── logging.py              # Structured logging setup
│   │   ├── register.py             # FastAPI app initialization & router registration
│   │   └── concepts.py             # Enum definitions (e.g., LogLevel)
│   │
│   ├── router/                     # HTTP endpoints
│   │   ├── health.py               # Health check endpoint
│   │   └── chat/
│   │       ├── endpoints.py        # /chat/whatsapp POST endpoint (Twilio webhook)
│   │       ├── models.py           # Request/Response Pydantic models
│   │       └── __init__.py
│   │
│   └── service/                    # Business logic & agent
│       └── chat/
│           ├── service.py          # MillaAgent (LangGraph-based agent)
│           ├── models.py           # LLMSettings, ToolSettings, Car models
│           ├── SYSTEM.md           # System prompt template for the agent
│           ├── stock.csv           # Car catalog (static data)
│           └── tools/              # Tool definitions for the agent
│               ├── catalog.py      # consultar_catalogo (search cars)
│               ├── financing.py    # calcular_financiamiento (financing calc)
│               ├── value.py        # Utility functions for tools
│               └── out_of_scope.py # fuera_de_alcance (guardrail)
│
└── docs/                           # Documentation
```

### Key Components

#### 1. **FastAPI App** (`main.py`, `backend/core/register.py`)
- Initializes FastAPI with middleware
- Registers routers (health check, chat)
- Loads configuration from environment

#### 2. **Chat Endpoint** (`backend/router/chat/endpoints.py`)
- `POST /chat/whatsapp`: Receives Twilio webhook
- Validates incoming WhatsApp messages
- Returns TwiML-formatted responses

#### 3. **MillaAgent** (`backend/service/chat/service.py`)
- LangGraph-based stateful agent
- Maintains conversation history per `user_id` (thread)
- Calls tools dynamically based on LLM reasoning
- Uses **InMemorySaver** for checkpointing (session state)
- Uses **InMemoryStore** for memory (conversation history)

#### 4. **Tools** (`backend/service/chat/tools/`)
- **catalog.py**: Search cars by price, mileage, brand, features
- **financing.py**: Calculate financing terms & monthly payments
- **value.py**: Common utility functions
- **out_of_scope.py**: Filters irrelevant queries

#### 5. **Configuration** (`backend/core/config.py`)
- Pydantic Settings for environment-based config
- Supports `.env` files for local development

---

## Features & Functionalities

### 🚗 Car Catalog Search
Users can ask for cars based on:
- **Price range** ("Tengo $200,000 pesos")
- **Mileage** ("Menos de 50,000 km")
- **Brand/Model** ("Quiero un Sentra 2022")
- **Features** ("Con Bluetooth y Apple CarPlay")

**Response**: Returns a list of matching cars with price, mileage, year, and features.

### 💰 Financing Calculator
Users can request financing options for a selected car:
- Calculates monthly payments
- Considers interest rates & loan terms
- Returns payment breakdown

**Response**: "Puedes financiar este auto en 12 / 24 / 36 / 48 meses..."

### ℹ️ General Q&A
Users can ask general questions about Kavak:
- "¿Quién es Kavak?"
- "¿Cómo funciona?"

**Response**: Pre-defined answers about the service.

### 🚫 Out-of-Scope Guardrail
Filters irrelevant queries like:
- "¿Cuál es el capital de Francia?"
- "Tell me a joke"

**Response**: "Lo siento, eso está fuera de mi alcance..."

---

## Quick Start

### Setup with Docker (Recommended)

#### Prerequisites
- Docker & Docker Compose installed
- Twilio & OpenAI API keys (if integrating with real services)

#### Steps

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd tech-interview-bot
   ```

2. **Create a `.env` file** (you can copy the `.env.example` file, adding the OpenAI API Key)

3. **Build and run with Docker Compose**
   ```bash
   docker compose up --build
   ```

4. **Verify the app is running**
   ```bash
   curl http://localhost:8000/health
   ```

5. **Test a chat message** (simulated)
   ```bash
   curl -X POST http://localhost:8000/chat/whatsapp \
     -d "Body=Estoy buscando in nissan&WaId=1234567890"
   ```

6. **Expose the endpoint using ngrok** (for Twilio integration)

   To integrate with Twilio, you need to expose your local server to the internet. Use **ngrok**:

   - **Install ngrok** (if not already installed):
     ```bash
     brew install ngrok  # macOS
     # or download from https://ngrok.com/download
     ```

   - **Start ngrok tunnel**:
     ```bash
     ngrok http 8000
     ```

   - **Copy the public URL** (e.g., `https://abcd-12-34-56-78.ngrok.io`)

   - **Configure Twilio webhook**:
     1. Go to Twilio Console → Your Phone Number
     2. Set the webhook URL to: `https://your-ngrok-url/chat/whatsapp`
     3. Method: `POST`

   Now your local app is accessible to Twilio! Messages sent to your WhatsApp number will be forwarded to your local development server.

#### Docker Compose Service Details
- **Image**: Built from `DOCKERFILE`
- **Port**: `8000` (host) → `8000` (container)
- **Volumes**: Code mounted for live reload (`--reload` enabled)
- **Restart**: Automatic on failure
- **Healthcheck**: Monitors `/` endpoint every 30s

#### To stop the container
```bash
docker compose down
```

---

### Setup without Docker (Local Development)

#### Prerequisites
- Python 3.13+ installed
- `uv` package manager installed

#### Steps

1. **Clone the repository**
   ```bash
   git clone <repo-url>
   cd tech-interview-bot
   ```

2. **Create a virtual environment**
   ```bash
   python3.13 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies using uv**
   ```bash
   uv sync
   ```

4. **Create a `.env` file** in the project root (you can copy the `.env.example` file, adding the OpenAI API Key)

5. **Run the FastAPI server**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

6. **Verify the app is running**
   ```bash
   curl http://localhost:8000/health
   ```
   Expected response:
   ```json
   {"status": "ok"}
   ```

7. **Access interactive API docs**
   Open http://localhost:8000/docs in your browser to explore the API interactively.

8. **Test a chat message**
   ```bash
   curl -X POST http://localhost:8000/chat/whatsapp \
     -d "Body=¿Qué autos tienes en $150,000?&WaId=1234567890"
   ```

9. **Expose the endpoint using ngrok** (for Twilio integration)

   To integrate with Twilio, expose your local server to the internet using **ngrok**:

   - **Install ngrok** (if not already installed):
     ```bash
     brew install ngrok  # macOS
     # or download from https://ngrok.com/download
     ```

   - **Start ngrok tunnel**:
     ```bash
     ngrok http 8000
     ```

   - **Copy the public URL** (e.g., `https://abcd-12-34-56-78.ngrok.io`)

   - **Configure Twilio webhook**:
     1. Go to Twilio Console → Your Phone Number
     2. Set the webhook URL to: `https://your-ngrok-url/chat/whatsapp`
     3. Method: `POST`

   Your local development server is now publicly accessible! Messages from WhatsApp will be forwarded to your local app for real-time testing and debugging.

---

## Configuration

### Environment Variables

| Variable          | Default               | Description                          |
|-------------------|-----------------------|--------------------------------------|
| `LOG_LEVEL`       | `INFO`                | Logging level (DEBUG, INFO, WARNING) |
| `LLM_MODEL`       | `gpt-4-turbo-preview` | OpenAI model identifier              |
| `LLM_API_KEY`     | *(required)*          | OpenAI API key                       |
| `LLM_TEMPERATURE` | `0.7`                 | LLM response creativity (0-1)        |
| `LLM_TIMEOUT`     | `60`                  | LLM request timeout (seconds)        |
| `LLM_MAX_TOKENS`  | `2048`                | Max tokens in LLM response           |

### Loading Configuration

The app loads settings from:
1. Environment variables (`.env` file or system)
2. `backend/core/config.py` (defaults)

Example `.env`:
```bash
LOG_LEVEL=DEBUG
LLM_TEMPERATURE=0.5
```

---

## API Endpoints

### Health Check
```http
GET /health
```
**Response**:
```json
{"status": "ok"}
```

### Chat Endpoint (Twilio Webhook)
```http
POST /chat/whatsapp
```

**Query Parameters**:
- `Body` (form): User message text
- `WaId` (form): WhatsApp user ID

**Response**:
- Content-Type: `application/xml`
- Body: TwiML-formatted message

**Example Request**:
```bash
curl -X POST http://localhost:8000/chat/whatsapp \
  -d "Body=Quiero financiar un auto&WaId=549123456789"
```

**Example Response**:
```xml
<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>
        Puedo ayudarte a encontrar el auto perfecto y calcular un plan de financiamiento...
    </Message>
</Response>
```

---

## Development

### Running Tests

Run all tests using **uv**:
```bash
uv run pytest tests/
```

Run tests for a specific module:
```bash
uv run pytest tests/test_router_health.py
uv run pytest tests/test_router_chat.py
```

Run tests with coverage:
```bash
uv run pytest tests/ --cov=backend --cov-report=html
```

**Test Structure**:
- `tests/test_router_health.py` - Health check endpoint tests
- `tests/test_router_chat.py` - Chat/WhatsApp endpoint tests
  - Request validation (missing parameters)
  - XML response format
  - Special character handling
  - Long message handling
  - Different user ID formats

### Linting & Formatting

```bash
uv run ruff check .
uv run ruff format .
```

## Production Strategy

The approach relies on a serverless or light container architecture to scale easily with peaks in messaging demand (WhatsApp).

### Phase 1: Containerization ✅
- **Status**: Complete
- **Rationale**: Isolates dependencies and guarantees the development environment is identical to the production environment
- **Deliverable**: `DOCKERFILE` & `compose.yml`

### Phase 2: State Migration (MVP)
- **Task**: Migrate the InMemoryStore to a scalable caching solution like Redis (or Memcached)
- **Rationale**: Session state becomes persistent and scalable, eliminating failures upon server restarts
- **Implementation**: Replace `InMemoryStore` with `RedisStore` in `backend/service/chat/service.py`

### Phase 3: Deployment Platform
- **Task**: Deploy the container on Google Cloud Run (or AWS Fargate/Azure Container Apps)
- **Rationale**: Offers autoscaling down to zero, pay-per-use, and handles HTTPS, which is vital for the Twilio webhook

### Phase 4: Final Connection (Twilio)
- **Task**: Configure the Twilio Webhook to point to the public domain of the deployed service
- **Rationale**: Replaces the temporary ngrok tunnel with a secure and permanent endpoint
- **Configuration**: Set Twilio webhook URL to `https://<your-cloud-run-url>/chat/whatsapp`

### Phase 5: Security & Observability
- **Task**: Implement centralized logging (e.g., Google Cloud Logging) and performance metrics
- **Rationale**: Proactive monitoring of service health and early detection of failures
- **Metrics to track**:
  - LLM latency
  - Tool usage & success rates
  - Error rates & types
  - Conversation completion rates

---

## Performance Evaluation

### Latency Metrics (Speed)

| Metric | Target | Notes |
|--------|--------|-------|
| **Total Latency** | < 1.5 seconds | Time from Twilio POST to TwiML response |
| **LLM Latency** | < 1.0 second | Largest contributor to total latency |
| **Tool Execution** | < 500ms | Catalog search & financing calculation |

### Tool Effectiveness Metrics (Functionality)

| Metric | Description |
|--------|-------------|
| **Tool Call Rate** | % of turns where agent attempted to use a tool |
| **Successful Tool Usage Rate** | % of tool calls that return valid results |
| **Catalog Search Accuracy** | % of queries that match relevant cars |

### Business Metrics (Conversion)

| Metric | Description |
|--------|-------------|
| **Quote Completion Rate** | % of sessions that complete a financing calculation |
| **Out-of-Scope Rate** | % of irrelevant queries (should be low) |
| **User Satisfaction** | Feedback score from WhatsApp conversations |

---

## Testing Strategy

### Unit/Integration Tests
```bash
pytest backend/service/chat/tools/
```
- Test `catalog.search_cars()` with simulated data
- Test `financing.calculate()` with known inputs
- Validate error handling for missing data

### Regression Tests (Golden Data)
1. Create a test dataset of 50-100 historical conversations:
   ```
   "I want a 2022 Sentra" → Expected tool calls: [consultar_catalogo]
   "Finance it" → Expected tool calls: [calcular_financiamiento]
   ```
2. Run the new agent version against the golden prompts
3. Compare tool calls and final responses for consistency

### A/B Tests (Canary Deployments)
1. Release new version to 5% of users
2. Monitor latency, error rates, and tool success rates
3. If metrics are acceptable, gradually roll out to 100% of users

---

## Roadmap

### High Priority
- [ ] Integration with a real database (RDS) to fetch real-time stock data instead of CSV
- [ ] Capability for users to upload files (e.g., photo of INE/passport) for credit pre-approval (Twilio Media Handling)
- [ ] Redis migration for persistent session state

### Medium Priority
- [ ] Implementation of Guardrails (e.g., NeMo Guardrails) to prevent harmful responses
- [ ] WhatsApp template support (Buttons/Quick Replies) for easier car selection
- [ ] Multi-language support (English, Portuguese)

### Low Priority
- [ ] Analytics dashboard for conversation metrics
- [ ] A/B testing framework for system prompt variations
- [ ] Voice note transcription support

---

## Troubleshooting

### "Error loading ASGI app. Could not import module 'main'"
- **Cause**: Working directory not set correctly in container
- **Solution**: Ensure `WORKDIR /app` is set correctly in `DOCKERFILE`

### "Connection refused to OpenAI API"
- **Cause**: Missing or invalid API key
- **Solution**: Set `LLM_API_KEY` environment variable with a valid OpenAI key

### "InMemoryStore lost data on restart"
- **Cause**: Using in-memory storage without persistence
- **Solution**: Migrate to Redis (Phase 2 of production strategy)

---

## License

See [LICENSE](./LICENSE) file for details.

---

## Support

For issues, feature requests, or questions:
1. Check the [Troubleshooting](#troubleshooting) section
2. Open an issue on GitHub
3. Contact the development team

---

**Last Updated**: December 2, 2025