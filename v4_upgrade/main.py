"""Vision Agent — Main Entry Point

Multi-expert vision analysis system with:
- Pluggable expert registry
- Cross-modal verification loop
- Structured report generation
- Vector memory (short-term + long-term)

Usage:
    python main.py
    → FastAPI server on http://127.0.0.1:8010
    → UI at http://127.0.0.1:8010/ui

Endpoints:
    POST /analyze  — Analyze an image (multipart: image + goal)
    GET  /health    — Health check
    GET  /ui        — HTML UI
"""
from __future__ import annotations

import base64
import json
import time
import uuid
import traceback
from pathlib import Path
from typing import Dict, Any, Optional, List

from fastapi import FastAPI, File, Form, UploadFile, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.middleware.cors import CORSMiddleware

from state import AgentState
from settings import get_config
from orchestrator.graph import run_agent

# =============================================
# App Initialization
# =============================================
app = FastAPI(title="Vision Agent", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================
# Helpers
# =============================================
def _now_trace_id() -> str:
    ts = time.strftime("%Y%m%d_%H%M%S")
    return f"trace_{ts}_{uuid.uuid4().hex[:8]}"


def _encode_image_to_b64(image_bytes: bytes, filename: str = "image.jpg") -> str:
    """Encode uploaded image bytes to base64."""
    return base64.b64encode(image_bytes).decode("utf-8")


def _read_image_from_path(image_path: str) -> bytes:
    """Read image from disk path."""
    p = Path(image_path)
    if not p.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    return p.read_bytes()


# =============================================
# UI
# =============================================
@app.get("/ui", response_class=HTMLResponse)
@app.get("/", response_class=HTMLResponse)
def ui():
    """Serve the HTML UI."""
    from ui.app import UI_HTML
    return HTMLResponse(UI_HTML)


# =============================================
# Health
# =============================================
@app.get("/health")
def health():
    cfg = get_config()
    return {
        "ok": True,
        "service": "Vision Agent v2.0",
        "llm_model": cfg.llm.model,
        "experts": ["v_scene", "v_ocr", "v_attribute", "v_chart"],
        "features": [
            "pluggable_experts",
            "cross_modal_verification",
            "structured_reports",
            "vector_memory",
        ],
    }


# =============================================
# Core API: /analyze
# =============================================
@app.post("/analyze")
async def analyze(
    image: Optional[UploadFile] = File(None),
    image_path: Optional[str] = Form(None),
    goal: str = Form("Describe this image in detail"),
    session_id: Optional[str] = Form(None),
):
    """Main analysis endpoint.

    Accepts either:
    - image (UploadFile): directly uploaded image
    - image_path (str): path to an image on disk

    Returns:
    {
        "ok": true,
        "trace_id": "...",
        "plan": [...],
        "expert_outputs": {...},
        "fused_facts": [...],
        "verification": {...},
        "correction_count": 0,
        "final_report": "Markdown report text..."
    }
    """
    trace_id = _now_trace_id()
    sid = session_id or f"session_{uuid.uuid4().hex[:8]}"

    try:
        # --- Decode image ---
        image_b64: Optional[str] = None
        original_path: Optional[str] = None

        if image is not None:
            img_bytes = await image.read()
            if img_bytes:
                image_b64 = _encode_image_to_b64(img_bytes, image.filename or "image.jpg")
                original_path = image.filename

        if image_b64 is None and image_path:
            img_bytes = _read_image_from_path(image_path)
            image_b64 = _encode_image_to_b64(img_bytes, Path(image_path).name)
            original_path = image_path

        if image_b64 is None:
            return JSONResponse(
                {"error": "No image provided. Please upload an image or specify image_path.", "trace_id": trace_id},
                status_code=400,
            )

        # --- Build initial state ---
        state: AgentState = {
            "user_query": goal.strip(),
            "image_b64": image_b64,
            "image_path": original_path,
            "modality": "image",
            "session_id": sid,
            "task_plan": [],
            "expert_outputs": {},
            "tool_calls": [],
            "tool_results": {},
            "fused_facts": [],
            "verification_report": None,
            "correction_count": 0,
            "memory_context": None,
            "long_term_hits": [],
            "final_report": None,
            "error": None,
        }

        # --- Retrieve long-term memory priors ---
        try:
            from memory.long_term import LongTermMemory
            ltm = LongTermMemory()
            scene_hint = f"Image analysis: {goal}"
            ltm_hits = ltm.query_similar(scene_hint, n_results=3)
            if ltm_hits:
                state["long_term_hits"] = ltm_hits
                state["memory_context"] = ltm.get_prior_context(scene_hint)
        except Exception as e:
            print(f"[Memory] Long-term query skipped: {e}")

        # --- Run pipeline ---
        state = run_agent(state)

        # --- Store verified facts in long-term memory ---
        try:
            ltm = LongTermMemory()
            scene_desc = ""
            scene_output = state.get("expert_outputs", {}).get("v_scene", {})
            if isinstance(scene_output, dict):
                scene_desc = scene_output.get("description", "")
            ltm.store_verified_facts(
                facts=state.get("fused_facts", []),
                image_description=scene_desc or goal,
            )
        except Exception as e:
            print(f"[Memory] Long-term store skipped: {e}")

        # --- Build response ---
        return {
            "ok": True,
            "trace_id": trace_id,
            "session_id": sid,
            "plan": state.get("task_plan", []),
            "expert_outputs": state.get("expert_outputs", {}),
            "fused_facts": state.get("fused_facts", []),
            "verification": state.get("verification_report", {}),
            "correction_count": state.get("correction_count", 0),
            "memory_hits": len(state.get("long_term_hits", [])),
            "final_report": state.get("final_report", ""),
        }

    except Exception as e:
        tb = traceback.format_exc()
        return JSONResponse(
            {
                "error": str(e),
                "trace_id": trace_id,
                "session_id": sid,
                "traceback": tb[:2000],
            },
            status_code=500,
        )


# =============================================
# Main
# =============================================
if __name__ == "__main__":
    import uvicorn
    cfg = get_config()
    print(f" Vision Agent v2.0")
    print(f" Server: http://{cfg.server.host}:{cfg.server.port}")
    print(f" UI:     http://{cfg.server.host}:{cfg.server.port}/ui")
    print(f" API:    http://{cfg.server.host}:{cfg.server.port}/analyze")
    print(f" LLM:    {cfg.llm.model}")
    print(f" Experts: v_scene, v_ocr, v_attribute, v_chart")
    print()
    uvicorn.run(
        "main:app",
        host=cfg.server.host,
        port=cfg.server.port,
        reload=False,
    )
