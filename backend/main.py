"""
Nemotron AI Studio — FastAPI Backend
Main application entry point.
"""
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from backend.config import get_settings
from backend.database.database import init_db
from backend.api import chat, conversations, documents, projects, agent, settings as settings_api, git

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

# Load settings
config = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """App startup and shutdown."""
    logger.info("🚀 Starting Nemotron AI Studio...")

    # Ensure directories exist
    for d in ["uploads", "data", "projects", "data/faiss_indexes"]:
        Path(d).mkdir(parents=True, exist_ok=True)

    # Initialize database
    init_db()
    logger.info("✅ Database initialized")
    logger.info(f"✅ Model: {config.nemotron_model}")
    logger.info(f"✅ API: {config.nvidia_base_url}")
    logger.info("✅ Nemotron AI Studio ready")

    yield

    logger.info("Shutting down Nemotron AI Studio...")


# Create FastAPI app
app = FastAPI(
    title="Nemotron AI Studio",
    description="Full-stack AI assistant powered by NVIDIA Nemotron-3-Super-120B",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS — allow the React frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global error handler — never expose stack traces
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error on {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again."},
    )


# Mount API routers
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(documents.router)
app.include_router(projects.router)
app.include_router(agent.router)
app.include_router(settings_api.router)
app.include_router(git.router)


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "ok",
        "model": config.nemotron_model,
        "api_url": config.nvidia_base_url,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=config.backend_host,
        port=config.backend_port,
        reload=True,
        log_level="info",
    )
