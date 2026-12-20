"""App settings: file paths, plus the Claude settings read from backend/.env."""

import os
from pathlib import Path

from dotenv import load_dotenv

# This file is backend/app/config.py, so going up two folders gives the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Folder that holds the CSV files.
DATA_DIR = PROJECT_ROOT / "data"

# Copy values from backend/.env into the environment (ANTHROPIC_API_KEY is read by the SDK itself).
load_dotenv(PROJECT_ROOT / "backend" / ".env")

# Which Claude model to use, and which prompt version ("v1" = raw tables only, "v2" = with views).
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v2")

# "Thinking power" levels the web app offers, and the Claude model behind each one.
# The user picks a level; only the backend knows which model that means.
POWER_LEVELS = {
    "light": "claude-haiku-5-5",  # fastest and cheapest
    "balanced": "claude-sonnet-5-5",
    "deep": "claude-opus-5-5",  # most careful; the model used in the evals
}
DEFAULT_POWER = os.getenv("DEFAULT_POWER", "deep")

# USD per million tokens, used to report the cost of each question.
# input, output, cache write, cache read
PRICES_PER_MILLION = {
    "claude-opus-5-5": (4.00, 20.00, 5.00, 0.20),
    "claude-sonnet-5-5": (2.00, 10.00, 2.50, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
}

# Web addresses allowed to call this API from a browser (CORS).
# Local development is always allowed; add the deployed frontend's address in FRONTEND_ORIGINS,
# comma-separated, e.g. FRONTEND_ORIGINS=https://atrean-portfolio.vercel.app
LOCAL_ORIGINS = ["http://localhost:5173", "http://127.0.0.1:5173"]
FRONTEND_ORIGINS = LOCAL_ORIGINS + [
    origin.strip().rstrip("/") for origin in os.getenv("FRONTEND_ORIGINS", "").split(",") if origin.strip()
]

# Most rows the agent sends back to the model and to the web app.
MAX_ROWS = 200
