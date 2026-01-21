import os
import sys
import asyncio
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

# Add current directory to path for imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

from database.db import init_db
from app.core.background_tasks import BackgroundTasks

# Initialize background tasks
bg_tasks = BackgroundTasks(
    download_dir=os.getenv("DOWNLOAD_DIR", "./downloads"),
    epub_dir=os.getenv("EPUB_DIR", "./epubs"),
)

from app.api import books

# Try to load the router
try:
    books_router = books.router
    # Set bg_tasks reference in the router module
    books.bg_tasks = bg_tasks
    print(f"Loaded books router with routes: {[route.path for route in books_router.routes]}")
except Exception as e:
    print(f"ERROR loading books router: {e}")
    import traceback
    traceback.print_exc()
    books_router = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Initializing database...")
    await init_db()
    print("Database initialized")

    # Start background scheduler in background
    asyncio.create_task(bg_tasks.start_background_scheduler())
    print("Background scheduler started")

    yield

    # Shutdown
    print("Shutting down...")


app = FastAPI(title="NovelBin Downloader", version="1.0.0", lifespan=lifespan)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers BEFORE static files
if books_router:
    app.include_router(books_router)
else:
    print("WARNING: Books router not loaded!")

@app.get("/api/test")
async def test_api():
    """Test API endpoint"""
    return {"status": "API working"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.get("/api")
async def api_info():
    """API info endpoint"""
    return {
        "message": "NovelBin Downloader API",
        "version": "1.0.0",
        "docs": "/docs",
    }


# MOUNT STATIC FILES LAST - this catches everything else
# Try multiple possible paths for frontend
possible_frontend_paths = [
    Path(__file__).parent.parent / "frontend",  # ../frontend from backend/
    Path(__file__).parent.parent.parent / "frontend",  # ../../frontend
    Path.cwd() / "frontend",  # ./frontend from cwd
]

frontend_dir = None
for path in possible_frontend_paths:
    if path.exists():
        frontend_dir = path
        print(f"Using frontend from: {frontend_dir}")
        break

if not frontend_dir:
    print("WARNING: Frontend directory not found. Web UI may not work.")
    print(f"Searched in: {[str(p) for p in possible_frontend_paths]}")


# Serve frontend files - don't use StaticFiles for root as it breaks API routes
@app.get("/")
async def serve_index():
    """Serve index.html"""
    if frontend_dir:
        index_file = frontend_dir / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
    return {"error": "Frontend not found"}


@app.get("/{path:path}")
async def serve_static(path: str):
    """Serve static files - but NOT API routes"""
    # Don't handle API routes here - let the routers handle them
    # FastAPI will handle 404 for these
    if path.startswith("api/") or path == "docs" or path == "openapi.json" or path.startswith("openapi"):
        return {"error": "API endpoint not found"}, 404
    
    if frontend_dir:
        # Try to serve as static file
        file_path = frontend_dir / path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        # Return index.html for any other path (SPA support)
        index_file = frontend_dir / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
    
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="Not found")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=os.getenv("DEBUG", "False") == "True",
    )
