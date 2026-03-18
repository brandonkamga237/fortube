"""
ForTube API - Main Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.api_router import create_router
from .core.config import get_settings


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    
    # Initialize settings
    settings = get_settings()
    
    # Create FastAPI app
    app = FastAPI(
        title="ForTube API",
        description="A modern YouTube downloader API with modular architecture",
        version="0.2.0",
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API router
    app.include_router(create_router())
    
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {"status": "healthy", "service": "fortube-api"}
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
