"""Entry point: creates the FastAPI app (like Spring's Application class).

Run from the backend folder:  uvicorn app.main:app --reload
Then open http://localhost:8000/docs to try the endpoints in the browser.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import FRONTEND_ORIGINS
from app.db.connection import get_connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the server starts: load the CSVs now, not on the first user's request."""
    get_connection()
    yield


app = FastAPI(title="Ask My Portfolio", lifespan=lifespan)

# The web app runs on another address (the Vite dev server locally, or the hosted frontend),
# so the browser needs permission to call this API. The list is in config.py.
app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(router)
