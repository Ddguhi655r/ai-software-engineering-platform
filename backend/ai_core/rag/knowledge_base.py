"""
Version-controlled platform documentation used by the RAG assistant.

This is trusted, first-party content (not user uploads), seeded into
the KnowledgeDocument table. Editing this file and re-running the seed
is how the assistant's knowledge is updated.
"""

DOCUMENTS = [
    {
        "title": "How the generation pipeline works",
        "section": "pipeline",
        "keywords": ["pipeline", "agents", "how", "works", "flow", "stages", "process"],
        "content": (
            "Your idea flows through four planning agents, then code generation, "
            "then verification. The agents are: CEO Agent (turns your idea into a "
            "structured project definition), Planner Agent (produces modules, "
            "milestones and tasks), Architecture Agent (designs layers, components, "
            "API endpoints and the database), and File Map Agent (decides exactly "
            "which files will be generated). After planning, the system pauses and "
            "shows you the plan for review. Once you approve, code generators write "
            "the actual Django and React files, a scaffolder adds deterministic "
            "boilerplate (manage.py, settings, Docker, CI), and the verification "
            "pipeline validates and build-tests everything before allowing download."
        ),
    },
    {
        "title": "Reviewing and editing the plan before generation",
        "section": "human_in_the_loop",
        "keywords": ["review", "edit", "approve", "plan", "change", "modify", "pause", "reject"],
        "content": (
            "After the planning agents finish, generation pauses and the plan is "
            "shown to you. You can edit the project definition, the plan, the "
            "architecture, and the file map before approving. Whatever you approve "
            "is what gets generated - the system recomputes its internal file "
            "contracts from your edited version, so renaming an entity or removing "
            "a file is respected consistently across all generated files. You can "
            "also reject the session entirely and start over with a new idea."
        ),
    },
    {
        "title": "Why a project fails verification",
        "section": "verification",
        "keywords": ["verification", "failed", "not verified", "download disabled", "error", "quality"],
        "content": (
            "A project is only downloadable after it passes verification. "
            "Verification runs seven checks: syntax, imports, dependencies, "
            "cross-file consistency, empty files, framework rules, and packaging - "
            "then actually installs dependencies in an isolated virtual environment "
            "and runs manage.py check, makemigrations, migrate, test, collectstatic "
            "and compileall, plus npm install and npm run build for the frontend. "
            "If something fails, the AutoFixEngine diagnoses the root cause and "
            "regenerates only the responsible file, then re-validates. This repeats "
            "at most three times. If it still fails, the verification report "
            "explains exactly which component is responsible and why."
        ),
    },
    {
        "title": "Understanding the quality score",
        "section": "quality",
        "keywords": ["quality", "score", "percent", "stars", "rating", "100"],
        "content": (
            "The quality score is a weighted average across categories: cross-file "
            "consistency and runtime carry the most weight (20 each), then syntax "
            "and frontend (15 each), imports and tests (10 each), then dependencies "
            "and docker (5 each). If a category genuinely cannot be evaluated in "
            "your environment - for example Docker is not installed - it is marked "
            "as not applicable and excluded from the average rather than scored "
            "zero, so you are not penalised for a missing external tool."
        ),
    },
    {
        "title": "Configuring the AI provider and API key",
        "section": "setup",
        "keywords": ["api key", "gemini", "openai", "claude", "provider", "setup", "configure", "env"],
        "content": (
            "The AI provider is set with the AI_PROVIDER environment variable in "
            "backend/.env. Supported values are gemini, openai, claude, deepseek and "
            "ollama. Each provider reads its own key: GEMINI_API_KEY, OPENAI_API_KEY, "
            "ANTHROPIC_API_KEY or DEEPSEEK_API_KEY. Ollama needs no key but requires a "
            "local Ollama server. A free Gemini key can be created at "
            "aistudio.google.com/apikey. Never commit your .env file - it is already "
            "listed in .gitignore."
        ),
    },
    {
        "title": "Running the platform locally",
        "section": "setup",
        "keywords": ["run", "start", "install", "localhost", "server", "npm", "setup"],
        "content": (
            "Backend: cd backend, pip install -r requirements.txt, python manage.py "
            "migrate, python manage.py runserver. Frontend: cd frontend, npm install, "
            "npm run dev, then open http://localhost:5173. The backend must be running "
            "on port 8000 for the frontend to reach it; CORS is already configured for "
            "the Vite dev server."
        ),
    },
    {
        "title": "What the generated project contains",
        "section": "output",
        "keywords": ["generated", "output", "structure", "files", "download", "zip", "contains"],
        "content": (
            "A generated project contains a runnable Django backend (manage.py, "
            "config/ with settings and urls, one app per module with models, "
            "serializers, views, urls, admin and migrations, plus a shared common/ "
            "package with pagination, permissions and utils), a React frontend "
            "(Vite, pages, API service modules and routing wired automatically), "
            "Dockerfiles and docker-compose.yml, a GitHub Actions workflow, a README "
            "with run instructions, and verification_report.json. The downloaded ZIP "
            "excludes .venv, node_modules and database files."
        ),
    },
    {
        "title": "Which frameworks are supported",
        "section": "limitations",
        "keywords": ["framework", "fastapi", "flask", "laravel", "node", "support", "language"],
        "content": (
            "Code generation currently supports Django REST Framework for the backend "
            "and React for the frontend. There are four backend generators (model, "
            "serializer, view, urls) and three frontend generators (page, component, "
            "service). FastAPI, Flask, Laravel, Spring Boot and NestJS are not "
            "supported yet - the system will not silently produce a broken project "
            "for them, it simply does not offer them."
        ),
    },
]
