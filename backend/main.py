from fastapi import FastAPI

app = FastAPI(
    title="Imago Sante",
    description="MedicalCallAgent API",
    version="1.0.0",
)


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "service": "MedicalCallAgent",
        "version": "1.0.0",
    }


from backend.api.calls import router as calls_router

app.include_router(calls_router)


from backend.api.agenda import router as agenda_router

app.include_router(agenda_router)
