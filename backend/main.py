from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import routers
from routers import calendar, repository, settings, upload

# Ensure the runtime data directory exists
DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Initialize FastAPI application
app = FastAPI(
    title="Java Practice Lab API",
    description="Local backend for syncing Java code with GitHub.",
    version="0.1.0",
)

# Configure CORS - allow frontend on http://localhost:5173 only
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health", tags=["Health"])
def get_health():
    """Returns application health status."""
    return {"status": "ok"}

# Register API routers
app.include_router(settings.router, prefix="", tags=["Settings"])
app.include_router(upload.router, prefix="", tags=["Upload"])
app.include_router(repository.router, prefix="", tags=["Repository"])
app.include_router(calendar.router, prefix="", tags=["Calendar"])

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
