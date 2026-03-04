from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.core.logger import logger
from app.api.routes import router

# Create FastAPI application
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    description="AI-powered document intelligence backend with multi-agent workflow",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Application startup")
    logger.info(f"Upload directory: {settings.upload_dir}")
    logger.info(f"Vector DB directory: {settings.vector_db_dir}")
    logger.info(f"Max file size: {settings.max_file_size} bytes")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Application shutdown")


@app.get("/api")
async def api_root():
    """API root endpoint"""
    return {
        "name": settings.api_title,
        "version": settings.api_version,
        "description": "AI-powered document intelligence backend",
        "endpoints": {
            "upload": "/api/v1/upload (POST)",
            "ask": "/api/v1/ask (POST)",
            "documents": "/api/v1/documents (GET)",
            "document_info": "/api/v1/documents/{document_id} (GET)",
            "document_chunks": "/api/v1/documents/{document_id}/chunks (GET)",
            "health": "/api/v1/health (GET)",
            "docs": "/api/docs (GET)"
        }
    }


@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": settings.api_title,
        "version": settings.api_version,
        "description": "AI-powered document intelligence backend",
        "endpoints": {
            "upload": "/api/v1/upload (POST)",
            "ask": "/api/v1/ask (POST)",
            "documents": "/api/v1/documents (GET)",
            "document_info": "/api/v1/documents/{document_id} (GET)",
            "document_chunks": "/api/v1/documents/{document_id}/chunks (GET)",
            "health": "/api/v1/health (GET)",
            "docs": "/api/docs (GET)"
        }
    }


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": str(exc),
            "status_code": 500
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
