<div align="center">

# 🧬 BioPath

**Turn a photo of any biology textbook chapter outline into a personalized, prerequisite-ordered study plan with verified resources, daily schedules, and an adaptive AI tutor.**

[![Agent Stack 48 Hackathon](https://img.shields.io/badge/Hackathon-Agent%20Stack%2048-15803D?style=for-the-badge&logo=google&logoColor=white)](https://lablab.build/ai-hackathons/agent-stack-48-ai-agents-hackathon)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/Agents-LangGraph-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://www.langchain.com/langgraph)
[![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Tavily](https://img.shields.io/badge/Search-Tavily-0F766E?style=for-the-badge)](https://tavily.com/)
[![Turso](https://img.shields.io/badge/Database-Turso%20%2F%20SQLite-4FF8D2?style=for-the-badge&logo=turso&logoColor=black)](https://turso.tech/)

</div>

---

## 📖 What is BioPath?

**BioPath** is an agentic biology study assistant built for the [Agent Stack 48 Hackathon](https://lablab.build/ai-hackathons/agent-stack-48-ai-agents-hackathon).

Students preparing for biology exams often start from a dense chapter outline without knowing which foundational topics to master first or which online resources to trust. Generic chatbots answer one question at a time, but they do not track prerequisites, verify web links, or adapt a study schedule when a student struggles.

BioPath solves this in one guided workspace: upload a chapter outline image, review the extracted topics, get a prerequisite-ordered curriculum, receive HTTP-verified study links from trusted biology sources, generate a daily study plan up to your exam date, and learn with an adaptive tutor and quiz engine.

---

## ✨ Core Features

| Feature | How It Works | Powered By |
| :--- | :--- | :--- |
| **📸 Chapter Outline Extraction** | Upload a `JPG`, `PNG`, or `WEBP` photo of a textbook outline; review and edit extracted topics before saving. | Gemini Vision |
| **🕸️ Prerequisite Ordering** | Builds a directed dependency graph and topologically sorts topics so foundational concepts always come first. | LangGraph |
| **🔗 Verified Learning Resources** | Searches trusted biology domains, checks links over HTTP to filter out broken pages, and scores relevance. | Tavily + HTTP Check + Gemini |
| **📅 Personalized Study Schedule** | Splits topics across available days based on exam date and daily study minutes, reserving a final revision day. | Study Planner Service |
| **🎓 Adaptive Tutor & Quizzes** | Generates clear explanations with everyday analogies, runs 3-question checks, reteaches missed concepts, and flags topics for revision after 3 failed attempts. | Gemini + Adaptive Tutor |

---

## 🏗️ System Architecture

BioPath runs a 4-page **Streamlit** workspace that automatically starts a **FastAPI** backend in the background, enabling single-command local execution and zero-config deployment on Streamlit Community Cloud.

```mermaid
flowchart TB
    subgraph UI["🖥️ Streamlit Multi-Page Workspace"]
        P1["📊 Study overview"]
        P2["🧬 Chapter & topics"]
        P3["📅 Study schedule"]
        P4["🎓 Tutor & quiz"]
    end

    subgraph API["⚡ FastAPI Backend (Auto-started on :8000)"]
        R1["/api/v1/outline"]
        R2["/api/v1/resources"]
        R3["/api/v1/study-plan"]
        R4["/api/v1/learn"]
    end

    subgraph AGENTS["🤖 AI & Agent Workflows"]
        A1["Gemini Vision\n(Outline Extraction)"]
        A2["LangGraph\n(Prerequisite Graph)"]
        A3["Tavily + HTTP Check + Gemini\n(Verified Resource Ranking)"]
        A4["Study Planner &\nAdaptive Tutor"]
    end

    subgraph DB["🗄️ Persistence Layer"]
        D1[("Turso libSQL (Cloud)\nor SQLite (Local)")]
    end

    UI -->|httpx| API
    R1 --> A1
    R1 --> A2
    R2 --> A3
    R3 --> A4
    R4 --> A4
    AGENTS --> DB
```

### 🛠️ Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | Streamlit | Multi-page interactive study workspace with custom light/dark theming |
| **Backend** | FastAPI + Uvicorn | REST API with automatic OpenAPI docs and background startup inside Streamlit |
| **Agent Orchestration** | LangChain + LangGraph | Prerequisite dependency graph construction and resource research workflows |
| **LLM & Vision** | Google Gemini | Image-to-outline extraction, topic dependency analysis, resource evaluation, tutoring |
| **Web Search** | Tavily API | Targeted search across trusted biology domains (`khanacademy.org`, `ncbi.nlm.nih.gov`, `openstax.org`, etc.) |
| **Database** | SQLAlchemy + Turso (`libsql`) / SQLite | Persistent storage for outlines, resources, study plans, and quiz history |

---

## 🖥️ Workspace Pages & API

### Workspace Pages

| Page | File | Purpose |
| :--- | :--- | :--- |
| **Study overview** | `app/frontend/app_pages/overview.py` | Progress dashboard, completion metrics, and revision flags |
| **Chapter & topics** | `app/frontend/app_pages/chapter.py` | Upload chapter outline photo, edit topics, order prerequisites, fetch verified links |
| **Study schedule** | `app/frontend/app_pages/schedule.py` | Set exam date & daily study minutes, generate daily plan, mark topics complete |
| **Tutor & quiz** | `app/frontend/app_pages/tutor.py` | Read topic explanations, take 3-question quizzes, receive targeted reteaching |

### Backend API Endpoints

| Prefix | Purpose |
| :--- | :--- |
| `GET /health` | Service health check |
| `/api/v1/outline` | Extract chapter outlines from images, save/confirm outlines, build prerequisite curriculum |
| `/api/v1/resources` | Search, HTTP-verify, evaluate, and retrieve ranked learning resources per topic |
| `/api/v1/study-plan` | Generate personalized daily study schedules, load saved plans, update topic completion |
| `/api/v1/learn` | Start adaptive tutor sessions, submit quiz answers, get reteaching & learning history |

> Interactive API docs are available at `http://localhost:8000/docs` when running locally.

---

