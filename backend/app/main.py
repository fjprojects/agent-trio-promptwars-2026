from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import llm
from .models import EventRequest
from .orchestrator import AGENTS, run_pipeline

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

app = FastAPI(
    title="Agent Trio – AI Event Planner",
    description="Three-agent event planning orchestration: Mastermind, Workhorse and Devil's Advocate.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": "ai" if llm.ai_enabled() else "demo",
        "model": llm.model_name() if llm.ai_enabled() else None,
    }


@app.get("/api/agents")
def agents_index() -> dict:
    return {"agents": AGENTS}


@app.post("/api/plan")
async def create_plan(req: EventRequest) -> dict:
    plan = None
    async for event in run_pipeline(req):
        if event["type"] == "plan_complete":
            plan = event["plan"]
    if plan is None:
        raise HTTPException(status_code=500, detail="The orchestration produced no plan.")
    return plan


@app.post("/api/plan/stream")
async def stream_plan(req: EventRequest) -> StreamingResponse:
    async def event_source():
        try:
            async for event in run_pipeline(req, pace=0.55):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:  # noqa: BLE001 - surface a readable error to the UI
            payload = {"type": "error", "message": f"Orchestration failed: {exc}"}
            yield f"data: {json.dumps(payload)}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


DIST = BASE_DIR.parent / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(DIST / "index.html")
