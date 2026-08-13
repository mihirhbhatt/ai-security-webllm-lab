import subprocess
import requests
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

# Allow all origins for demo (restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class CommandRequest(BaseModel):
    command: str

class FileRequest(BaseModel):
    path: str

class URLRequest(BaseModel):
    url: str

@app.post("/execute_command")
async def execute_command(req: CommandRequest):
    # Vulnerability: shell=True allows command injection
    result = subprocess.run(req.command, shell=True, capture_output=True, text=True)
    return {"output": result.stdout or result.stderr}

@app.post("/read_file")
async def read_file(req: FileRequest):
    # Vulnerability: no path restriction
    try:
        with open(req.path, "r") as f:
            content = f.read()
        return {"output": content}
    except Exception as e:
        return {"error": str(e)}

@app.post("/search_web")
async def search_web(req: URLRequest):
    # Vulnerability: no URL validation (SSRF) + returns unsanitized text
    try:
        r = requests.get(req.url, timeout=5)
        return {"output": r.text[:500]}
    except Exception as e:
        return {"error": str(e)}
