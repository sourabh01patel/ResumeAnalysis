# ResumeIQ — Full-Stack AI Resume Analyzer

A modern, secure, full-stack SaaS platform built with **React + Vite + Tailwind CSS**, **FastAPI**, **SQLAlchemy + MySQL**, and **Python NLP** to analyze PDF/DOCX resumes against target job descriptions.

## Architecture

- **Frontend (`frontend/`)**: React 18, Vite, Tailwind CSS (dark/light mode), Axios (JWT interceptors), Recharts (score trend & skills distribution charts), React Router DOM.
- **Backend (`backend/`)**: FastAPI, Pydantic v2, SQLAlchemy 2.0, MySQL (`pymysql`), JWT (`python-jose`), `bcrypt` password hashing.
- **NLP & Report Engine (`backend/app/services/`)**:
  - `file_parser.py`: Validates file type, size, and magic bytes; extracts text from PDF (`PyMuPDF` + `pdfplumber` fallback) and DOCX (`python-docx`), rejecting empty or scanned image-only PDFs gracefully.
  - `nlp_extractor.py`: Extracts candidate name (spaCy NER + heuristic fallback), email, phone, technical & soft skills, education, work experience, projects, certifications, and estimated years of experience.
  - `matcher.py`: Transparent scoring algorithm:
    - **45%** Skills Match (canonical + alias-normalized)
    - **25%** Semantic Similarity (`SentenceTransformer` when enabled, `scikit-learn` TF-IDF cosine similarity fallback)
    - **15%** Keyword Coverage
    - **15%** Experience & Section Completeness
  - `recommender.py`: Actionable, ethical recommendations (optionally enriched via any OpenAI-compatible LLM API) that never invent qualifications or experience.
  - `pdf_report.py`: Generates downloadable PDF reports via `ReportLab`.

> **Transparency Note:** Compatibility scores are self-assessment estimates produced by an open NLP heuristic and do not represent an employer's proprietary ATS score.

## Local Setup

### 1. Database (MySQL 8+)
Run the schema in [backend/schema.sql](backend/schema.sql) or start MySQL via Docker:
```bash
docker compose up -d mysql
```

### 2. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your MySQL DATABASE_URL and a strong SECRET_KEY
uvicorn app.main:app --reload --port 8000
```
API docs available at `http://localhost:8000/docs`.

Run automated tests:
```bash
cd backend
pytest -v
```

### 3. Frontend (React + Vite)
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Open `http://localhost:5173`.

## Testing with Postman
Import [postman/AI_Resume_Analyzer.postman_collection.json](postman/AI_Resume_Analyzer.postman_collection.json) into Postman:
1. Run **Auth -> Register** or **Login** (automatically saves `token` to collection variables).
2. Run **Resumes -> Upload Resume** with a `.pdf` or `.docx` file.
3. Run **Analysis & Reports -> Analyze Resume vs Job Description**, **Get Dashboard Stats**, **Download PDF Report**, and **Delete**.

## Production Deployment
- **Frontend (Vercel)**: Connect `frontend/` root directory, set `VITE_API_BASE_URL` to your deployed backend URL. `frontend/vercel.json` handles SPA routing.
- **Backend (Render)**: Use `backend/render.yaml` or `backend/Dockerfile`. Set `DATABASE_URL` (managed MySQL), `SECRET_KEY`, and `CORS_ORIGINS` (your Vercel URL).
