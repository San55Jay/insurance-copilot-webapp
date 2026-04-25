# Urban SMB Insurance Readiness MVP

This repository is a full-stack MVP scaffold for an urban small business insurance readiness tool built with:

- React + Vite frontend
- FastAPI backend
- PostgreSQL database
- Docker Compose for local orchestration

It includes:

- A seeded underwriting-readiness questionnaire
- Weighted insurance readiness scoring
- Readiness bands (`Strong`, `Moderate`, `Needs Attention`)
- Assessment persistence
- A plain-language report payload with action plan and broker summary
- Underwriting packet prep with document uploads
- Broker-facing HTML export that can be printed to PDF

## Project Structure

```text
.
├── backend
│   ├── app
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   └── scoring.py
│   └── requirements.txt
├── frontend
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src
│       ├── api.js
│       ├── App.jsx
│       ├── main.jsx
│       └── styles.css
├── .env.example
└── docker-compose.yml
```

## MVP Features

- Questionnaire API with seeded urban SMB readiness categories and questions
- Weighted readiness scoring engine
- Stored assessments and responses
- Summary report endpoint with underwriting guidance
- Multi-step frontend flow for insurance readiness intake

## Local Development

### 1. Copy environment variables

```bash
cp .env.example .env
```

### 2. Run with Docker Compose

```bash
docker compose up --build
```

Services:

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Postgres: `localhost:5432`

## Manual Backend Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Manual Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

## Core API Endpoints

- `GET /health`
- `GET /api/v1/questions`
- `POST /api/v1/assessments`
- `GET /api/v1/assessments/{assessment_id}`
- `GET /api/v1/assessments/{assessment_id}/report`
- `GET /api/v1/assessments/{assessment_id}/packet`
- `POST /api/v1/assessments/{assessment_id}/documents`
- `GET /api/v1/assessments/{assessment_id}/broker-export`
- `GET /api/v1/assessments/{assessment_id}/broker-export.pdf`

## Scoring Model

Each answer includes a numeric `value`. The final score is calculated as:

```text
weighted_score = sum(answer_value * question_weight)
readiness_score = (weighted_score / max_possible_score) * 100
```

Default readiness bands:

- `Strong`: 0 to < 35
- `Moderate`: 35 to < 70
- `Needs Attention`: 70 to 100

## Suggested Next Steps

- Add multilingual guidance for first-time and non-English-speaking business owners
- Add renewal gap detection against existing policies
- Add test coverage for scoring and API workflows
