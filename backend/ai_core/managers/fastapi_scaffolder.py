from __future__ import annotations

from ai_core.models import FileModel


class FastAPIScaffolder:
    """
    Deterministic infrastructure for a generated FastAPI backend.

    Mirrors ProjectScaffolder's role on the Django side: everything here
    is identical in every project and must be correct, so it is written
    by code rather than by the AI - database session wiring, JWT auth,
    the app entrypoint, config and packaging.
    """

    def scaffold(self, project, modules: list[str], entities: dict[str, str]) -> list[FileModel]:
        files: list[FileModel] = []

        files.append(self._file("backend/app/__init__.py", ""))
        files.append(self._file("backend/app/config.py", self._config()))
        files.append(self._file("backend/app/database.py", self._database()))
        files.append(self._file("backend/app/auth.py", self._auth()))
        files.append(self._file("backend/app/main.py", self._main(project, modules)))

        for module in modules:
            files.append(self._file(f"backend/app/{module}/__init__.py", ""))

        files.append(self._file("backend/requirements.txt", self._requirements()))
        files.append(self._file("backend/.env.example", self._env_example()))
        files.append(self._file("backend/Dockerfile", self._dockerfile()))

        # Root packaging files, matching what PackagingValidator requires
        # of every project regardless of framework.
        # The frontend Dockerfile normally comes from ProjectScaffolder's
        # Django-specific infra step, so FastAPI projects need their own.
        files.append(self._file("frontend/Dockerfile", self._frontend_dockerfile()))
        files.append(self._file("docker-compose.yml", self._compose()))
        files.append(self._file(".gitignore", self._gitignore()))
        files.append(self._file("README.md", self._readme(project, modules)))

        return files

    @staticmethod
    def _frontend_dockerfile() -> str:
        return """FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
"""

    @staticmethod
    def _compose() -> str:
        return """services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=sqlite:////data/app.db
      - SECRET_KEY=${SECRET_KEY:-change-me}
    volumes:
      - backend_data:/data

  frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    environment:
      - VITE_API_BASE_URL=http://localhost:8000
    depends_on:
      - backend

volumes:
  backend_data:
"""

    @staticmethod
    def _gitignore() -> str:
        return """__pycache__/
*.py[cod]
.venv/
venv/
*.db
.env
node_modules/
dist/
.DS_Store
"""

    @staticmethod
    def _readme(project, modules: list[str]) -> str:
        name = getattr(project, "project_name", "Generated Project") or "Generated Project"
        description = getattr(project, "description", "") or ""
        module_list = "\n".join(f"- `{module}`" for module in modules) or "- (none)"

        return f"""# {name}

{description}

Built with FastAPI (SQLAlchemy + Pydantic v2) and React.

## Modules

{module_list}

## Running the backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env           # then set SECRET_KEY
uvicorn app.main:app --reload
```

Interactive API docs: http://localhost:8000/docs

## Running the frontend

```bash
cd frontend
npm install
npm run dev
```

## Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Create an account, returns a token |
| POST | `/api/auth/login` | Obtain an access token |
| GET | `/api/auth/me` | The signed-in user |

All module endpoints require a `Bearer` token.

## With Docker

```bash
docker compose up --build
```
"""

    # ------------------------------------------------------------------

    @staticmethod
    def _file(path: str, content: str) -> FileModel:
        return FileModel(
            path=path, generator="", module="", language="python",
            description="Deterministic FastAPI scaffold file.", content=content,
        )

    @staticmethod
    def _config() -> str:
        return '''"""Application settings, read from the environment."""

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    DATABASE_URL: str = os.environ.get("DATABASE_URL", "sqlite:///./app.db")
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "change-me-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]


settings = Settings()
'''

    @staticmethod
    def _database() -> str:
        return '''"""Database engine, session factory and the FastAPI dependency."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# check_same_thread is a SQLite-only requirement; passing it to another
# driver raises, so it is applied conditionally.
connect_args = (
    {"check_same_thread": False}
    if settings.DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Declarative base shared by every model in this project."""


def get_db() -> Generator[Session, None, None]:
    """Yields a session and always closes it, even on error."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''

    @staticmethod
    def _auth() -> str:
        return '''"""JWT authentication: user model, routes and the current-user dependency."""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from passlib.context import CryptContext
from pydantic import BaseModel, ConfigDict, EmailStr
from sqlalchemy import String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.config import settings
from app.database import Base, get_db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# bcrypt hashes at most 72 bytes and newer backends raise instead of
# truncating, so long passwords would crash registration with a 500.
# Truncating here matches bcrypt's own documented behaviour.
BCRYPT_MAX_BYTES = 72


def hash_password(password: str) -> str:
    return pwd_context.hash(password.encode("utf-8")[:BCRYPT_MAX_BYTES].decode("utf-8", "ignore"))


def verify_password(password: str, hashed: str) -> bool:
    candidate = password.encode("utf-8")[:BCRYPT_MAX_BYTES].decode("utf-8", "ignore")
    return pwd_context.verify(candidate, hashed)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

router = APIRouter(prefix="/api/auth", tags=["auth"])


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(150), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))

    def __repr__(self) -> str:
        return f"<User {self.username}>"


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


def create_access_token(subject: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    return jwt.encode(
        {"sub": subject, "exp": expires},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """Resolves the signed-in user, or rejects the request."""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        username = payload.get("sub")
    except jwt.PyJWTError:
        raise credentials_error

    if not username:
        raise credentials_error

    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_error

    return user


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> Token:
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="That username is taken.")

    user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.commit()

    return Token(access_token=create_access_token(user.username))


@router.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
) -> Token:
    user = db.query(User).filter(User.username == form.username).first()

    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return Token(access_token=create_access_token(user.username))


@router.get("/me", response_model=UserRead)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
'''

    @staticmethod
    def _main(project, modules: list[str]) -> str:
        imports = "\n".join(
            f"from app.{module}.routers import router as {module}_router"
            for module in modules
        )
        includes = "\n".join(
            f'app.include_router({module}_router, prefix="/api")'
            for module in modules
        )
        name = getattr(project, "project_name", "Generated API") or "Generated API"

        return f'''"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.auth import router as auth_router
{imports}

# Import order matters: every model module must be imported before
# create_all so its table is registered on the shared Base.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="{name}", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
{includes}


@app.get("/health", tags=["health"])
def health() -> dict:
    return {{"status": "ok"}}
'''

    @staticmethod
    def _requirements() -> str:
        return """fastapi>=0.115
uvicorn[standard]>=0.32
sqlalchemy>=2.0
pydantic[email]>=2.9
python-jose[cryptography]>=3.3
pyjwt>=2.9
passlib[bcrypt]>=1.7
bcrypt>=4.0,<5.0
python-multipart>=0.0.12
python-dotenv>=1.0
httpx>=0.27
pytest>=8.3
"""

    @staticmethod
    def _env_example() -> str:
        return """DATABASE_URL=sqlite:///./app.db
SECRET_KEY=
CORS_ORIGINS=http://localhost:5173
"""

    @staticmethod
    def _dockerfile() -> str:
        return """FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
"""
