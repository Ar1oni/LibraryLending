from fastapi import FastAPI
from app.routers import authors, books, categories, loans, members, reports

app = FastAPI(
    title="Library Lending API",
    description="REST API for managing a library's books, members, and loan records.",
    version="0.1.0",
)

app.include_router(categories.router, prefix="/api/v1")
app.include_router(authors.router, prefix="/api/v1")
app.include_router(books.router, prefix="/api/v1")
app.include_router(members.router, prefix="/api/v1")
app.include_router(loans.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")


@app.get("/api/v1/health", tags=["health"])
def health_check():
    return {"status": "ok", "library": "open"}
