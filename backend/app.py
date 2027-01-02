"""Loopback API and compiled dashboard served from the same origin."""
import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import uvicorn

from backend.config import ROOT, Settings
from backend.db import migrate
from backend.lab import Lab, router
from demo_vault.service import audit_rows, ledger_path

log = logging.getLogger("uvicorn.error")


def create_app(settings: Settings) -> FastAPI:
    """Migrate on startup. A migration error prevents a healthy service from starting."""
    lab = Lab(settings)
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.revision = migrate(settings.database)
        log.info(json.dumps({"event": "database_ready", "revision": app.state.revision}))
        try:
            yield
        finally:
            await lab.close()

    app = FastAPI(title="Sisyphus Lab", version="0.1.0", lifespan=lifespan)

    @app.get("/api/health")
    def health():
        """Report service readiness and the applied schema version without exposing paths."""
        return {"status": "ready", "schema_version": app.state.revision}

    @app.get("/api/vault/audit")
    def vault_audit(session: str | None = None):
        """Evaluator-only read endpoint for sanitized local audit events."""
        return audit_rows(ledger_path(settings.database), session)

    from backend.dataset_api import router as dataset_router
    app.include_router(dataset_router(settings.database.resolve()))
    from diagnosis.store import router as diagnosis_router
    app.include_router(diagnosis_router(settings.database))
    from backend.pilot_api import router as pilot_router
    app.include_router(pilot_router())
    from backend.timing_api import router as timing_router
    app.include_router(timing_router())
    from backend.phase10c_api import router as phase10c_router
    app.include_router(phase10c_router())
    from backend.phase10d_api import router as phase10d_router
    app.include_router(phase10d_router())
    from backend.phase10e_api import router as phase10e_router
    app.include_router(phase10e_router())
    from backend.phase10e_closeout_api import api as closeout_api
    app.include_router(closeout_api)
    from backend.phase10e_completion_api import api as completion_api
    app.include_router(completion_api)
    from backend.phase11_api import api as phase11_results_api
    app.include_router(phase11_results_api)
    app.include_router(router(lab))
    app.mount("/", StaticFiles(directory=ROOT / "frontend/dist", html=True, check_dir=False), name="dashboard")
    return app


if __name__ == "__main__":
    config = Settings.from_env()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    uvicorn.run(create_app(config), host="127.0.0.1", port=config.port, log_config=None)
