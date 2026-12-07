from typing import Dict, List, Tuple

# Categorized Technical Skills: canonical name -> lowercase aliases
PROGRAMMING_LANGUAGES: Dict[str, List[str]] = {
    "Python": ["python", "python3", "python 3"],
    "JavaScript": ["javascript", "es6", "ecmascript"],
    "TypeScript": ["typescript"],
    "Java": ["java", "jdk", "j2ee"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp", ".net", "dotnet"],
    "Go": ["golang", "go lang"],
    "Rust": ["rust"],
    "PHP": ["php"],
    "Ruby": ["ruby"],
    "Swift": ["swift"],
    "Kotlin": ["kotlin"],
    "SQL": ["sql", "t-sql", "pl/sql"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3", "scss", "sass"],
}

FRAMEWORKS_AND_LIBRARIES: Dict[str, List[str]] = {
    "FastAPI": ["fastapi", "fast api"],
    "Flask": ["flask"],
    "Django": ["django", "django rest framework", "drf"],
    "React": ["react", "reactjs", "react.js"],
    "Next.js": ["next.js", "nextjs"],
    "Vue.js": ["vue", "vuejs", "vue.js"],
    "Angular": ["angular", "angularjs"],
    "Tailwind CSS": ["tailwind", "tailwind css", "tailwindcss"],
    "Node.js": ["node.js", "nodejs"],
    "Express.js": ["express.js", "expressjs", "express js"],
    "Spring Boot": ["spring boot", "springboot"],
    "Ruby on Rails": ["ruby on rails", "rails"],
    "PyTorch": ["pytorch"],
    "TensorFlow": ["tensorflow", "keras"],
    "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Pytest": ["pytest", "py.test"],
    "Jest": ["jest", "vitest", "react testing library"],
    "SQLAlchemy": ["sqlalchemy"],
}

DATABASES: Dict[str, List[str]] = {
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres", "psql"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "SQLite": ["sqlite", "sqlite3"],
    "Elasticsearch": ["elasticsearch", "elastic search"],
    "Oracle": ["oracle db", "oracle database"],
    "SQL Server": ["sql server", "mssql", "microsoft sql server"],
}

TOOLS_AND_PLATFORMS: Dict[str, List[str]] = {
    "Docker": ["docker", "dockerfile", "docker-compose", "docker compose"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git", "github", "gitlab", "bitbucket"],
    "AWS": ["aws", "amazon web services", "ec2", "s3", "aws lambda", "rds"],
    "Azure": ["azure", "microsoft azure"],
    "GCP": ["gcp", "google cloud", "google cloud platform"],
    "Terraform": ["terraform"],
    "CI/CD": ["ci/cd", "cicd", "github actions", "gitlab ci", "jenkins"],
    "Linux": ["linux", "ubuntu", "bash", "shell scripting"],
    "Kafka": ["kafka", "apache kafka"],
    "Apache Spark": ["apache spark", "pyspark"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Postman": ["postman"],
    "Jira": ["jira"],
}

CONCEPTS_AND_DOMAINS: Dict[str, List[str]] = {
    "REST API": ["rest api", "rest apis", "restful api", "restful apis", "restful", "restful web services"],
    "GraphQL": ["graphql"],
    "Microservices": ["microservices", "distributed systems"],
    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning", "neural networks"],
    "NLP": ["nlp", "natural language processing", "spacy", "nltk"],
    "LLM": ["llm", "large language models", "langchain", "rag"],
    "Data Analysis": ["data analysis", "data analytics", "exploratory data analysis"],
    "Automated Testing": ["automated testing", "unit testing", "integration testing", "tdd"],
    "Cybersecurity": ["cybersecurity", "owasp", "oauth", "oauth2", "jwt"],
    "Agile": ["agile", "scrum", "kanban"],
}

TECHNICAL_SKILLS: Dict[str, List[str]] = {
    **PROGRAMMING_LANGUAGES,
    **FRAMEWORKS_AND_LIBRARIES,
    **DATABASES,
    **TOOLS_AND_PLATFORMS,
    **CONCEPTS_AND_DOMAINS,
}

SOFT_SKILLS: Dict[str, List[str]] = {
    "Communication": ["communication", "written communication", "verbal communication", "presentation"],
    "Leadership": ["leadership", "team lead", "mentoring", "mentorship"],
    "Problem Solving": ["problem solving", "problem-solving", "analytical thinking", "troubleshooting"],
    "Teamwork": ["teamwork", "collaboration", "cross-functional", "team player"],
    "Time Management": ["time management", "prioritization", "deadline-driven"],
    "Adaptability": ["adaptability", "fast learner", "continuous learning"],
    "Critical Thinking": ["critical thinking", "decision making"],
    "Project Management": ["project management", "stakeholder management"],
    "Attention to Detail": ["attention to detail", "detail-oriented"],
}

# Legitimate related-but-non-equivalent skill relationships:
# missing_skill -> list of (related_resume_skill, explanation)
RELATED_SKILLS_MAP: Dict[str, List[Tuple[str, str]]] = {
    "FastAPI": [
        ("Flask", "Both are Python web frameworks, though FastAPI uses async/type hints natively."),
        ("Django", "Both are Python backend frameworks, though FastAPI is ASGI-first and lighter."),
    ],
    "Flask": [
        ("FastAPI", "Both are lightweight Python web frameworks with different sync/async models."),
        ("Django", "Both are Python web frameworks, though Flask is micro-framework style."),
    ],
    "Django": [
        ("FastAPI", "Both are Python web frameworks, though Django is batteries-included."),
        ("Flask", "Both are Python web frameworks, though Django includes built-in ORM/admin."),
    ],
    "PostgreSQL": [
        ("MySQL", "Both are relational SQL databases, though PostgreSQL has distinct dialects/features."),
        ("SQLite", "Both are relational SQL databases, though PostgreSQL is server-grade."),
        ("SQL", "General SQL knowledge transfers, though PostgreSQL-specific administration differs."),
    ],
    "MySQL": [
        ("PostgreSQL", "Both are relational SQL databases with different dialects and tooling."),
        ("SQLite", "Both are relational SQL databases, though MySQL is client-server."),
        ("SQL", "General SQL knowledge transfers, though MySQL-specific features differ."),
    ],
    "Pytest": [
        ("Automated Testing", "Testing concepts transfer, though Pytest syntax and fixtures are specific."),
        ("Jest", "Both are testing frameworks, though Pytest is for Python and Jest is for JS."),
    ],
    "Kubernetes": [
        ("Docker", "Containerization experience with Docker is foundational for Kubernetes orchestration."),
    ],
    "AWS": [
        ("Azure", "Cloud architecture concepts transfer across AWS and Azure."),
        ("GCP", "Cloud architecture concepts transfer across AWS and GCP."),
    ],
    "Azure": [
        ("AWS", "Cloud architecture concepts transfer across Azure and AWS."),
        ("GCP", "Cloud architecture concepts transfer across Azure and GCP."),
    ],
    "GCP": [
        ("AWS", "Cloud architecture concepts transfer across GCP and AWS."),
        ("Azure", "Cloud architecture concepts transfer across GCP and Azure."),
    ],
    "Next.js": [
        ("React", "Next.js is built on React, though SSR/App Router patterns are specific."),
    ],
    "TypeScript": [
        ("JavaScript", "TypeScript is a typed superset of JavaScript."),
    ],
}

SECTION_HEADERS = {
    "education": ["education", "academic background", "qualifications", "academic qualifications"],
    "experience": ["experience", "work experience", "employment", "professional experience", "work history"],
    "projects": ["projects", "key projects", "personal projects", "academic projects"],
    "certifications": ["certifications", "certificates", "licenses", "credentials"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack"],
    "summary": ["summary", "professional summary", "objective", "profile", "about me"],
}
