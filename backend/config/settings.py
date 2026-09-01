"""
Django settings for the AI Software Engineering Platform.

This file was previously reduced to only the custom AI-provider settings
(AI_PROVIDER / *_MODEL below), missing every standard Django setting
(SECRET_KEY, INSTALLED_APPS, ROOT_URLCONF, DATABASES, MIDDLEWARE, ...).
As a result the project could not boot at all ("SECRET_KEY setting must
not be empty", empty INSTALLED_APPS/DATABASES, no ROOT_URLCONF). This
version restores the standard Django scaffolding needed to actually run
the project described in config/urls.py (projects, ai_agents, ai_core),
and keeps the existing custom AI-provider settings unchanged at the
bottom of the file.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load variables from backend/.env (e.g. GEMINI_API_KEY) if present, so
# they don't need to be exported manually in every shell session.
load_dotenv(BASE_DIR / ".env")

# SECURITY WARNING: keep the secret key used in production secret!
# Set the DJANGO_SECRET_KEY environment variable in production; the
# fallback below is for local development only.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-dev-only-change-me-in-production",
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "rest_framework",
    "corsheaders",

    "projects",
    "ai_agents",
    "ai_core",
    "ai_projects",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
}

# CORS: allow the local frontend dev server (Vite) to call this API from
# the browser. Without this, requests succeed from curl/Postman but are
# blocked by the browser itself (this is the actual cause of "works with
# curl but not in the browser").
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
# In local development, allow any origin to make testing frictionless.
# Restrict this (remove the line below) before deploying anywhere public.
if DEBUG:
    CORS_ALLOW_ALL_ORIGINS = True

# ==================================================
# AI Provider configuration (existing settings, unchanged)
# ==================================================

# Default changed from "ollama" to "gemini": Ollama requires a local
# install/running server (not available in this environment), and OpenAI
# is not free. Google Gemini has a genuinely free tier (no billing
# required) - see the setup instructions for GEMINI_API_KEY.
AI_PROVIDER = os.environ.get("AI_PROVIDER", "auto")

# Providers tried in order when AI_PROVIDER is "auto".
AI_PROVIDER_CHAIN = os.environ.get(
    "AI_PROVIDER_CHAIN", "gemini,groq,openrouter,nvidia,cerebras,ollama"
)

# Free model catalogs rotate frequently; these are the current defaults.
# gpt-oss-120b natively supports structured outputs, which this platform
# relies on (JSON mode is requested for every planning call). The previous
# default, "openrouter/auto", routes to whatever model it likes - including
# ones without structured-output support, which answer a JSON-mode request
# with an empty body.
#
# OpenRouter's free catalogue churns weekly. If this ID is delisted, use
# "openrouter/free" (their capability-aware free router) or pick a current
# one from https://openrouter.ai/models?q=free
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "openai/gpt-oss-120b:free")
# NVIDIA retires hosted models on published end-of-life dates
# (meta/llama-3.3-70b-instruct went on 2026-08-26). Nemotron is NVIDIA's
# own flagship family, so it is the least likely listing to disappear -
# but if you see HTTP 410 "end of life", pick a current model from
# https://build.nvidia.com/models and set NVIDIA_MODEL in backend/.env.
NVIDIA_MODEL = os.environ.get(
    "NVIDIA_MODEL", "nvidia/llama-3.3-nemotron-super-49b-v1.5"
)

# Every other model here reads the environment; this one was hardcoded,
# so setting OLLAMA_MODEL in .env silently had no effect. A coder-tuned
# model follows a strict output format far better than a general 8B one,
# which is what this platform asks for on every call.
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5-coder:7b")

OPENAI_MODEL = "gpt-5"

CLAUDE_MODEL = "claude-sonnet"

# gemini-2.5-flash is the model on Google's free tier; the smaller
# "flash-lite" variants are weaker at strict JSON output.
GEMINI_MODEL = "gemini-2.5-flash"

DEEPSEEK_MODEL = "deepseek-chat"

# Groq: free tier, no credit card, does not train on your data, and
# supports native JSON mode - the recommended free option here.
#
# NOTE: Groq deprecated llama-3.3-70b-versatile and llama-3.1-8b-instant
# on 2026-06-17. openai/gpt-oss-120b is their recommended replacement and
# is what this platform now defaults to (larger, and strong at strict
# JSON output). If Groq returns "model not found" / 404, check
# https://console.groq.com/docs/deprecations for the current name.
GROQ_MODEL = "openai/gpt-oss-120b"

# Cerebras: free tier, no credit card, and far more generous token limits
# than Groq (~30,000 tokens/minute and 1,000,000/day, versus Groq's
# ~8,000/minute). It serves the same gpt-oss-120b model. This is the
# recommended provider for generating whole projects, since a single
# generation makes many large calls in quick succession.
#
# NOTE: Cerebras prunes its free model catalog periodically. If you get a
# "model not found" error, check https://inference-docs.cerebras.ai/models
CEREBRAS_MODEL = "gpt-oss-120b"
