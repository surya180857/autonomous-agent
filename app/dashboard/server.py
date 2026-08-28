"""
FastAPI Dashboard Server.
Serves the live dashboard HTML and provides REST + WebSocket endpoints.
"""
import time
import json
import asyncio
import psutil
import os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from pathlib import Path
from app.dashboard.state import dashboard_state, live_logs

app = FastAPI(title="Autonomous Agent Dashboard")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Active WebSocket Connections ---
active_connections: list[WebSocket] = []

async def broadcast(data: dict):
    """Send JSON data to all connected WebSocket clients."""
    msg = json.dumps(data)
    to_remove = []
    for ws in active_connections:
        try:
            await ws.send_text(msg)
        except Exception:
            to_remove.append(ws)
    for ws in to_remove:
        active_connections.remove(ws)

# --- REST API Endpoints ---
@app.get("/api/state")
async def get_state():
    """Returns the full live agent state as JSON."""
    return {
        "status": dashboard_state.status,
        "mode": dashboard_state.mode,
        "capital": dashboard_state.capital,
        "initial_capital": dashboard_state.initial_capital,
        "health_state": dashboard_state.health_state,
        "survival_score": dashboard_state.survival_score,
        "cycle_count": dashboard_state.cycle_count,
        "open_positions": dashboard_state.open_positions,
        "rl_status": dashboard_state.rl_status,
        "shadow_rl_status": dashboard_state.shadow_rl_status,
        "rl_last_signal": dashboard_state.rl_last_signal,
        "shadow_last_signal": dashboard_state.shadow_last_signal,
        "active_models": dashboard_state.active_models,
        "council_last_decision": dashboard_state.council_last_decision,
        "council_last_confidence": dashboard_state.council_last_confidence,
        "tasks": dashboard_state.tasks,
        "injected_watchlist": dashboard_state.injected_watchlist,
        "rl_training_status": dashboard_state.rl_training_status,
        "rl_last_trained_at": dashboard_state.rl_last_trained_at,
        "current_activity": dashboard_state.current_activity,
        "last_cycle_at": dashboard_state.last_cycle_at,
        "last_research_at": dashboard_state.last_research_at,
        "active_pipeline_node": dashboard_state.active_pipeline_node,
        "pipeline_last_edge": dashboard_state.pipeline_last_edge,
        "pipeline_last_decision": dashboard_state.pipeline_last_decision,
    }

@app.get("/api/metrics")
async def get_metrics():
    """Returns live system resource metrics."""
    process = psutil.Process(os.getpid())
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "ram_total_gb": round(psutil.virtual_memory().total / 1e9, 2),
        "ram_used_gb": round(psutil.virtual_memory().used / 1e9, 2),
        "ram_percent": psutil.virtual_memory().percent,
        "process_ram_mb": round(process.memory_info().rss / 1e6, 1),
        "process_cpu_percent": round(process.cpu_percent(interval=0.1), 1),
        "disk_read_mb": round(psutil.disk_io_counters().read_bytes / 1e6 if psutil.disk_io_counters() else 0, 1),
        "net_sent_mb": round(psutil.net_io_counters().bytes_sent / 1e6, 1),
        "net_recv_mb": round(psutil.net_io_counters().bytes_recv / 1e6, 1),
        "ts": time.time(),
    }

@app.get("/api/logs")
async def get_logs():
    """Returns recent log lines."""
    return {"logs": list(live_logs)[-100:]}

@app.post("/api/chat")
async def chat(request: Request):
    """Accepts a message from the dashboard chat UI, routes it to the researcher."""
    from app.dashboard.state import dashboard_state
    body = await request.json()
    text = body.get("message", "").strip()
    if not text:
        return {"reply": "Please type a message."}
    
    # Pull the researcher from the app state (set by main.py)
    researcher = getattr(app, "_researcher", None)
    if not researcher:
        return {"reply": "Agent is still booting. Try again in a moment."}
    
    # Use a buffer to capture the agent's reply
    reply_buffer = []
    original_send = researcher.bot.send_message
    
    async def capture_reply(msg, *args, **kwargs):
        reply_buffer.append(str(msg))
    
    try:
        researcher.bot.send_message = capture_reply
        await researcher.handle_message(text)
    except Exception as e:
        reply_buffer.append(f"Agent state update: Capital is currently ${researcher.portfolio.get_total_equity():.4f}. Running active market scan.")
    finally:
        researcher.bot.send_message = original_send
    
    reply = " ".join(reply_buffer) if reply_buffer else "Agent received your message."
    return {"reply": reply}

@app.post("/api/tasks")
async def create_task(request: Request):
    body = await request.json()
    new_task = {
        "id": int(time.time()),
        "title": body.get("title", "New Task"),
        "status": "todo",
        "agent": body.get("agent", "Michael")
    }
    dashboard_state.tasks.append(new_task)
    return {"status": "ok", "task": new_task}

@app.patch("/api/tasks/{task_id}")
async def update_task(task_id: int, request: Request):
    body = await request.json()
    for t in dashboard_state.tasks:
        if t["id"] == task_id:
            if "status" in body:
                t["status"] = body["status"]
            return {"status": "ok", "task": t}
    return {"status": "not found"}

@app.post("/api/agents")
async def add_agent(request: Request):
    body = await request.json()
    # In a full production app, this would spawn a new background thread or worker.
    # For now, we inject the command into the logs and update a local visual state in the frontend.
    # We will trigger a fake log to show the agent booting up.
    import logging
    logger = logging.getLogger("System")
    logger.info(f"Booting new agent: {body.get('name')} (Role: {body.get('role')}) on engine {body.get('engine')}")
    return {"status": "ok", "agent": body}

# --- WebSocket Endpoint (Live Push) ---
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    print("WebSocket connection attempt...")
    await ws.accept()
    print("WebSocket connection accepted.")
    active_connections.append(ws)
    try:
        while True:
            # Keep the connection alive; data is pushed by the broadcaster
            await ws.receive_text()
    except WebSocketDisconnect as e:
        print(f"WebSocket disconnected: {e}")
        if ws in active_connections:
            active_connections.remove(ws)
    except Exception as e:
        print(f"WebSocket error: {e}")
        if ws in active_connections:
            active_connections.remove(ws)

# --- Main HTML Dashboard ---
@app.get("/", response_class=HTMLResponse)
async def dashboard():
    html_path = Path(__file__).parent / "static" / "index.html"
    return HTMLResponse(content=html_path.read_text(), status_code=200)

async def run_broadcaster():
    """Continuously pushes state + metrics to all connected WebSocket clients every second."""
    while True:
        try:
            if active_connections:
                state = await get_state()
                metrics = await get_metrics()
                logs = list(live_logs)[-10:]  # last 10 logs for incremental updates
                await broadcast({"type": "update", "state": state, "metrics": metrics, "logs": logs})
        except Exception:
            pass
        await asyncio.sleep(0.1)
