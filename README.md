# AI Software Engineering Platform

Turns a plain-language software idea into a complete, **verified**, runnable
Django or FastAPI + React project.

The word that matters is *verified*. The platform does not hand you code and
hope it works: it installs the dependencies, runs the migrations, imports every
module, executes the generated test suite, and builds the frontend. If any of
that fails, the project is rejected and the download is blocked. A project is
only released once it has been proven to run.

---

## Why this is different from asking a chatbot for code

A language model asked for a Django project produces files that look correct
and frequently are not: a serializer referencing a field the model does not
have, a URL pointing at a view that was never written, an import of a package
missing from `requirements.txt`. The errors are individually small and
collectively fatal.

This platform closes that gap with two ideas.

**The structure is decided before the model writes anything.** A deterministic
`ProjectGraph` fixes the exact symbol names and a closed import whitelist for
every file, then orders them topologically. The model fills in implementations
inside a contract it cannot violate, instead of inventing the architecture and
the code at the same time.

**Nothing is trusted until it is executed.** Fourteen validators and verifiers
check the output, and the runtime verifier runs it in a real subprocess. "It
imports cleanly" is a measurement here, not an assumption.

---

## Architecture

```
Idea
 |- CEO Agent            interprets the request, sets scope
 |- Planner Agent        modules, entities, relationships
 |- Architecture Agent   layering and data design
 |- FileMap Agent        the exact file list
 |
 |- >> HUMAN REVIEW <<   you approve, edit, or reject the plan
 |
 |- Code Generators      run in parallel dependency waves
 |- Code Reviewer Agent  reviews generated modules in context
 |- Scaffolder           framework-aware project skeleton
 |- Verification         install -> migrate -> import -> test -> build
```

The pause for human review is deliberate. Generation is the expensive step, so
the plan is confirmed while changes are still cheap.

---

## What is in the box

| | |
|---|---|
| Backend | 217 Python files, ~18,600 lines |
| Frontend | 73 JS/JSX files, ~8,700 lines |
| Core engine | 155 modules under `ai_core/` |
| Agents | 5 in the generation pipeline |
| Validators and verifiers | 14 |
| Platform regression tests | 37, all passing |

**Generated projects include** JWT authentication, model/serializer/view
layers, real foreign-key relationships, a deterministic test suite, seed data,
a React frontend with a shared authenticated API client, and Docker files.

**Frameworks:** Django REST Framework or FastAPI, selected from the idea.

**Interface:** full Arabic and English with genuine RTL layout, dark mode, and
an animated UI built in plain CSS and canvas with no WebGL dependency.

---

## Resilience

Free AI provider tiers change constantly. During development one model was
retired mid-project, another moved behind a paid plan, and a third began
returning empty responses. The platform is built for that reality:

- A configurable provider chain with automatic failover
- Retired models (HTTP 410), missing models (404) and exhausted quotas are
  each recognised and skipped, with the reason reported once
- A provider proven dead is remembered for the run instead of being retried
  before every request
- Proactive token-budget pacing that stays under a provider's limit rather
  than discovering it through rejections
- Ollama support, so generation can run entirely locally with no quota at all

---

## Setup

### The quick way

**Windows:** double-click `START.bat`.
**macOS / Linux:** run `./start.sh` (first time: `chmod +x start.sh`).

It checks that Python and Node are installed, installs whatever is
missing, migrates the database, starts both servers and opens the
browser. The first run takes a few minutes; later ones are quick,
because it skips every step that is already done.

### Or by hand

### Backend

```bash
cd backend

python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt

cp .env.example .env           # then add one API key
python manage.py migrate       # REQUIRED
python manage.py runserver
```

> `python manage.py migrate` must be run once after downloading, and again
> after every update. Skipping it causes
> `no such table: ai_core_generationsession`.

You need **one** API key. Free options are listed in `.env.example`, with
Ollama as a fully local fallback that needs no key at all.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173/ai-builder`.

### Tests

```bash
cd backend
python manage.py test tests
```

---

## Engineering notes

Every regression test in `backend/tests/` exists because of a real failure
found by running the code, not by reading it. A few worth calling out.

**Verification silently passed everything on Windows.** The virtual-environment
path was built in POSIX form before the environment existed, so every
verification step raised `FileNotFoundError`, was recorded as "skipped", and
skipped counted as passed. Broken projects shipped as "verified, 100%". A
missing command is now a failure, never a skip.

**The auto-fix engine could overwrite `manage.py`,** producing a project that
passed verification because the file it needed had been replaced. Protected
paths and a post-fix sanity check now prevent this.

**Validators were all-or-nothing.** One missing optional field discarded an
otherwise complete planning run. They now repair what is recoverable and
reject only genuinely unusable output, logging every repair.

**Generated FastAPI authentication crashed on any password over 72 bytes,** a
bcrypt limit that would have broken every registration. Found by running the
generated application, not by reading it.

The pattern holds across all of them: these were found by execution. That is
why the platform executes what it produces.

---

## Status

Actively developed. The generation pipeline, verification, both frameworks and
the full test suite work end to end.

The platform is designed to run **locally**. Deploying it as a public service
would require sandboxing the execution step, since it runs generated code by
design.

## Security

This runs code that a language model wrote, from an idea you typed. On your
own machine that is the point. It is **not** hardened for public hosting: the
API endpoints are open, `DEBUG` defaults to on, and sessions have no owner.
Run it locally, and read `DEPLOYMENT.md` before exposing it to anyone else.

## Licence

MIT - see `LICENSE`.
