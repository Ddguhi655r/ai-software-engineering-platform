#!/usr/bin/env bash
# ===================================================================
#  Launcher for macOS and Linux.
#
#  The same sequence as START.bat: check the tools are present, install
#  what is missing, migrate the database, then start both servers. The
#  logic is deliberately identical so a fix to one is easy to mirror in
#  the other.
#
#  Run it with:  ./start.sh
#  (first time:  chmod +x start.sh)
# ===================================================================

set -u
cd "$(dirname "$0")"

echo
echo " ================================================"
echo "  AI Software Engineering Platform"
echo " ================================================"
echo

fail() {
    echo " [X] $1"
    echo
    exit 1
}

# --- Python --------------------------------------------------------
PYTHON=""
for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1; then
        PYTHON="$candidate"
        break
    fi
done
[ -n "$PYTHON" ] || fail "Python is not installed. Install Python 3.11 or newer."
echo " [OK] $($PYTHON --version)"

command -v node >/dev/null 2>&1 || fail "Node.js is not installed. Install the LTS version from https://nodejs.org"
echo " [OK] Node.js $(node --version)"
echo

# --- Backend dependencies -----------------------------------------
if [ ! -x "backend/venv/bin/python" ]; then
    echo " Setting up the backend for the first time. This takes a"
    echo " couple of minutes and only happens once."
    echo
    "$PYTHON" -m venv backend/venv || fail "Could not create the virtual environment."
fi

echo " Checking backend packages..."
backend/venv/bin/python -m pip install --quiet --upgrade pip
backend/venv/bin/python -m pip install --quiet -r backend/requirements.txt \
    || fail "Could not install the backend packages. Check your internet connection."
echo " [OK] Backend packages ready"

# --- Configuration -------------------------------------------------
# Without .env there is no AI provider, and the failure surfaces much
# later as an unhelpful error during planning.
if [ ! -f "backend/.env" ]; then
    cp backend/.env.example backend/.env
    echo
    echo " [!] Created backend/.env from the example."
    echo "     Open it and add ONE API key before generating a project."
    echo
fi

# --- Database ------------------------------------------------------
# Required after every download and update. Skipping it produces
# "no such table: ai_core_generationsession".
echo " Preparing the database..."
(cd backend && venv/bin/python manage.py migrate --noinput >/dev/null) \
    || fail "The database step failed. Run: cd backend && venv/bin/python manage.py migrate"
echo " [OK] Database ready"

# --- Frontend dependencies ----------------------------------------
# node_modules is deliberately not shipped - it would take the
# download from about 1MB to several hundred.
if [ ! -d "frontend/node_modules" ]; then
    echo
    echo " Setting up the interface for the first time. This takes a"
    echo " few minutes and only happens once."
    echo
    (cd frontend && npm install) || fail "Could not install the interface packages."
fi
echo " [OK] Interface packages ready"
echo

# --- Start both servers -------------------------------------------
echo " Starting the servers..."
(cd backend && venv/bin/python manage.py runserver) &
BACKEND_PID=$!
(cd frontend && npm run dev) &
FRONTEND_PID=$!

# Both children are stopped together, so Ctrl-C does not leave one
# server running and holding its port.
cleanup() {
    echo
    echo " Stopping..."
    kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
    wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
    exit 0
}
trap cleanup INT TERM

sleep 8
URL="http://localhost:5173/ai-builder"
if command -v open >/dev/null 2>&1; then
    open "$URL"
elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$URL" >/dev/null 2>&1
fi

echo
echo " ================================================"
echo "  Running."
echo
echo "  Interface : $URL"
echo "  Backend   : http://localhost:8000"
echo
echo "  Press Ctrl-C to stop both."
echo " ================================================"
echo

wait
