from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.db.session import Base, engine, ensure_schema_columns
from backend.app.api.endpoints import router as api_router

# Initialize database tables and apply safe column additions
Base.metadata.create_all(bind=engine)
ensure_schema_columns()

app = FastAPI(
    title="Project Mapan - Node A API",
    description="Scenario-Based Occupational Fit Assessment Prototype (Node A)",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "message": "Project Mapan Node A API",
        "docs_url": "/docs",
        "status": "running"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
