![AWS-chatbot- — AI-Powered Society Chatbot Command Center](https://raw.githubusercontent.com/areendubey/areendubey/main/assets/neon-divider.svg)

<h1 align="center" style="font-family:'Courier New',Courier,monospace; color:#FFFFFF;">AWS-chatbot-</h1>
<p align="center" style="font-family:'Courier New',Courier,monospace; color:#39FF88;">
  AI-Powered Society Chatbot &mdash; RAG &bull; Google Gemini &bull; Qdrant
</p>

<p align="center">
  <img src="https://skillicons.dev/icons?i=python,docker" alt="tech stack"/>
</p>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ OVERVIEW</summary>

<br>

AI-powered society chatbot built with Retrieval-Augmented Generation (RAG), Google Gemini, and Qdrant vector database. Designed for event discovery, FAQs, and secure registration support for campus societies and events.

Built with a modular FastAPI backend, containerized deployment, and a test suite covering chat, health, and escalation flows.

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ PROBLEM STATEMENT</summary>

<br>

Campus societies and event organizers need a responsive, always-available assistant to handle event discovery, frequently asked questions, and registration support. Traditional static webpages and email threads are slow and don't scale. This project deploys an intelligent RAG chatbot that grounds responses in society-specific knowledge while supporting secure registration workflows.

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ FEATURES</summary>

<br>

- RAG pipeline with Google Gemini for grounded generation
- Qdrant vector database for semantic document retrieval
- Event discovery and FAQ question answering
- Secure registration support with rate limiting
- Email service integration for notifications
- Dev escalation workflow for unresolved queries
- REST API with Pydantic schema validation
- Dockerized for consistent deployment
- Test suite (unit + integration) via pytest

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ TECHNOLOGY STACK</summary>

<br>

<p align="center">
  <img src="https://skillicons.dev/icons?i=python,docker" alt="technology stack"/>
</p>

**Languages:** Python<br>
**Frameworks:** FastAPI<br>
**AI/ML:** Google Gemini (RAG generation)<br>
**Vector DB:** Qdrant<br>
**DevOps:** Docker, Docker Compose<br>
**Testing:** pytest<br>
**Validation:** Pydantic schemas

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ ARCHITECTURE</summary>

<br>

```
Client --> FastAPI API --> Orchestrator --> Retriever (Qdrant) --> Gemini (LLM)
                                   |-- Email Service
                                   |-- Rate Limiter
                                   |-- Session Manager
```

The backend follows a layered architecture: API routers delegate to services, which coordinate retrieval, generation, escalation, and communication. All configuration is centralized and environment-driven via `.env`.

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ REPOSITORY STRUCTURE</summary>

<br>

```
AWS-chatbot-/
├── app/
│   ├── api/              # API route handlers (v1)
│   ├── core/             # Config, security, logging, rate limiting
│   ├── db/               # Database models, migrations, dependencies
│   ├── providers/        # External providers (Gemini)
│   ├── schemas/          # Pydantic request/response schemas
│   ├── services/         # Chat, events, retrieval, guardrails
│   └── main.py           # FastAPI entry point
├── tests/
│   ├── unit/             # Unit tests (chat, health)
│   └── conftest.py       # Test fixtures
├── scripts/              # Utility and escalation scripts
├── docs/                 # Documentation (WALKTHROUGH.md)
├── .env.example          # Environment variable template
├── .dockerignore
├── .gitignore
├── .python-version
├── compose.yaml          # Docker Compose (with Qdrant + Postgres services)
├── Dockerfile
├── pyproject.toml
├── requirements.txt
└── README.md
```

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ INSTALLATION</summary>

<br>

```bash
# Clone the repository
git clone https://github.com/areendubey/AWS-chatbot-.git
cd AWS-chatbot-

# Copy environment template and configure
cp .env.example .env
# Edit .env with your Gemini API key and Qdrant settings

# Build and run with Docker Compose
docker-compose up --build
```

The compose stack includes the FastAPI backend, Qdrant vector database, and PostgreSQL.

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ USAGE</summary>

<br>

```bash
# Run tests
pytest tests/

# Run ruff lint
ruff check .

# Start the API locally (without Docker)
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API exposes endpoints for chat, events, registrations, and health checks. See `docs/WALKTHROUGH.md` for detailed API usage.

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ FUTURE IMPROVEMENTS</summary>

<br>

- Frontend chat UI
- Multi-society tenant isolation
- Citation/source attribution in responses
- Analytics dashboard for query volume

<br>

</details>

---

<details>
<summary style="font-family:'Courier New',Courier,monospace; font-size:1.1em; color:#FFFFFF; cursor:pointer;">▾ CREDITS &amp; LICENSE</summary>

<br>

Author: Areen Dubey &mdash; https://github.com/areendubey<br>
Part of the cyberpunk command center portfolio.

<br>

</details>

![divider](https://raw.githubusercontent.com/areendubey/areendubey/main/assets/neon-divider.svg)

<p align="center" style="color:#666; font-family:'Courier New',Courier,monospace; font-size:0.85em;">
  AWS-chatbot- &bull; AI-Powered Society Chatbot &bull; RAG &bull; Gemini &bull; Qdrant
</p>
