from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
from agents.router import route_command
from database.db import init_db, save_post, get_posts, get_analytics

app = FastAPI(title="Oizom CXO Agent System", version="2.0.0")

# Allow frontend to call this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    init_db()

# ─── HEALTH CHECK ────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "status": "running",
        "system": "Oizom CXO Agent System",
        "version": "2.0.0",
        "cxos": ["vrushank", "jainam", "sohil", "samarpit", "kruti"]
    }

@app.get("/health")
def health():
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    return {
        "status": "healthy",
        "api_key_set": bool(api_key and api_key != "sk-ant-your-key-here")
    }

# ─── REQUEST MODELS ──────────────────────────────────────────
class CommandRequest(BaseModel):
    message: str
    cxo: str  # vrushank, jainam, sohil, samarpit, kruti
    task: Optional[str] = "write"  # write, plan, research, qc, analyse

class SavePostRequest(BaseModel):
    cxo: str
    topic: str
    content: str
    format: Optional[str] = ""
    pillar: Optional[str] = ""

# ─── MAIN COMMAND ENDPOINT ───────────────────────────────────
@app.post("/command")
async def command(req: CommandRequest):
    valid_cxos = ["vrushank", "jainam", "sohil", "samarpit", "kruti"]
    if req.cxo.lower() not in valid_cxos:
        raise HTTPException(status_code=400, detail=f"Invalid CXO. Choose from: {valid_cxos}")
    
    try:
        result = await route_command(
            message=req.message,
            cxo=req.cxo.lower(),
            task=req.task or "write"
        )
        return {"status": "success", "cxo": req.cxo, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ─── CXO INFO ENDPOINTS ──────────────────────────────────────
@app.get("/cxo/all")
def get_all_cxos():
    return {
        "cxos": [
            {"id": "vrushank", "name": "Vrushank Vyas", "role": "COO", "target": "8K → 20K", "core_truth": "Systems built right compound silently. Results speak."},
            {"id": "jainam", "name": "Jainam Mehta", "role": "CBO", "target": "Global partnerships", "core_truth": "The world gets better when the right people find each other."},
            {"id": "sohil", "name": "Sohil Patel", "role": "CTO", "target": "8K → 20K", "core_truth": "Experiment. Iterate. Build technology that solves real-world problems."},
            {"id": "samarpit", "name": "Samarpit", "role": "VP Sales", "target": "8K → 20K", "core_truth": "Collecting data is infrastructure. Distributing data is impact."},
            {"id": "kruti", "name": "Kruti Davda", "role": "Environment Lead", "target": "7K → 20K", "core_truth": "Environmental accountability is not optional — it must be systemic."},
        ]
    }

@app.get("/cxo/{cxo_name}/persona")
def get_persona(cxo_name: str):
    valid_cxos = ["vrushank", "jainam", "sohil", "samarpit", "kruti"]
    if cxo_name not in valid_cxos:
        raise HTTPException(status_code=404, detail="CXO not found")
    
    memory_path = f"memory/{cxo_name}.md"
    try:
        with open(memory_path, "r") as f:
            return {"cxo": cxo_name, "persona": f.read()}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Persona file not found")

# ─── POST MANAGEMENT ENDPOINTS ───────────────────────────────
@app.post("/posts/save")
def save_post_endpoint(req: SavePostRequest):
    try:
        post_id = save_post(
            cxo=req.cxo,
            topic=req.topic,
            content=req.content,
            format=req.format,
            pillar=req.pillar
        )
        return {"status": "saved", "post_id": post_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/posts/{cxo_name}")
def get_posts_endpoint(cxo_name: str, limit: int = 20):
    try:
        posts = get_posts(cxo=cxo_name, limit=limit)
        return {"cxo": cxo_name, "posts": posts}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analytics/{cxo_name}")
def get_analytics_endpoint(cxo_name: str):
    try:
        analytics = get_analytics(cxo=cxo_name)
        return {"cxo": cxo_name, "analytics": analytics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
