from fastapi import FastAPI


from contextlib import asynccontextmanager
from starlette.concurrency import run_in_threadpool
from backend.services.model_warmup import warmup_models


@asynccontextmanager
async def lifespan(app):
    app.state.model_warmup = await run_in_threadpool(
        warmup_models
    )
    yield


app = FastAPI(
    lifespan=lifespan,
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

from fastapi import Depends
from backend.security.auth import require_staff
from backend.api.auth import router as auth_router

app.include_router(auth_router)

app.include_router(
    agenda_router,
    dependencies=[Depends(require_staff)]
)
