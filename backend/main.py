import os, asyncio
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
from typing import Any
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

TOKEN = os.getenv("GITHUB_TOKEN", "")
OWNER = os.getenv("GITHUB_OWNER", "")
REPO = os.getenv("GITHUB_REPO", "")
API = "https://api.github.com"
app = FastAPI(title="FitOps CI/CD Monitor")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5174","http://127.0.0.1:5174"],
                   allow_methods=["GET"], allow_headers=["*"])

def headers():
    h = {"Accept":"application/vnd.github+json", "X-GitHub-Api-Version":"2022-11-28"}
    if TOKEN: h["Authorization"] = f"Bearer {TOKEN}"
    return h

async def gh(path):
    if not OWNER or not REPO:
        raise HTTPException(503, "Set GITHUB_OWNER and GITHUB_REPO in backend/.env")
    async with httpx.AsyncClient(timeout=20) as c:
        r = await c.get(f"{API}/repos/{OWNER}/{REPO}/{path}", headers=headers())
        if r.status_code >= 400:
            raise HTTPException(r.status_code, f"GitHub API error: {r.text[:500]}")
        return r.json()

@app.get("/api/config")
def config():
    return {"owner": OWNER, "repo": REPO, "configured": bool(OWNER and REPO),
            "authenticated": bool(TOKEN)}

@app.get("/api/runs")
async def runs():
    data = await gh("actions/runs?per_page=30")
    return {"workflow_runs": data.get("workflow_runs", [])}

@app.get("/api/runs/{run_id}")
async def run_detail(run_id: int):
    run, jobs = await asyncio.gather(
        gh(f"actions/runs/{run_id}"),
        gh(f"actions/runs/{run_id}/jobs?per_page=100")
    )
    return {"run": run, "jobs": jobs.get("jobs", [])}

@app.get("/api/branches")
async def branches():
    return await gh("branches?per_page=100")

@app.get("/api/pulls")
async def pulls():
    return await gh("pulls?state=all&per_page=30")

@app.get("/api/deployments")
async def deployments():
    return await gh("deployments?per_page=20")

@app.get("/api/run-logs/{run_id}")
async def logs(run_id: int):
    if not OWNER or not REPO:
        raise HTTPException(503, "Repository not configured")
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as c:
        r = await c.get(f"{API}/repos/{OWNER}/{REPO}/actions/runs/{run_id}/logs", headers=headers())
        if r.status_code >= 400:
            raise HTTPException(r.status_code, "Could not retrieve logs; check token permissions.")
        return {"message":"GitHub provides logs as a ZIP archive. Open the workflow run in GitHub to inspect/download full logs.",
                "github_url": f"https://github.com/{OWNER}/{REPO}/actions/runs/{run_id}"}

@app.get("/")
def index():
    return FileResponse(os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "index.html"))
app.mount("/assets", StaticFiles(directory=os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")), name="assets")
