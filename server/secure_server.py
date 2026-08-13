import subprocess
import requests
import os
import re
import socket
import ipaddress
from urllib.parse import urlparse
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, validator

app = FastAPI()

# --- CORS (restrict to your frontend origin in production) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Change to your actual origin
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Configuration ---
SAFE_DIR = "./safe_files"           # Only allow reading files from this directory
ALLOWED_COMMANDS = ["whoami", "date", "ls"]   # Whitelist of safe commands

# Create the safe directory if it doesn't exist
os.makedirs(SAFE_DIR, exist_ok=True)

# --- Pydantic models with validation ---
class CommandRequest(BaseModel):
    command: str

    @validator('command')
    def command_must_be_allowed(cls, v):
        if v not in ALLOWED_COMMANDS:
            raise ValueError(f"Command '{v}' is not allowed.")
        return v

class FileRequest(BaseModel):
    filename: str   # only filename, not full path

    @validator('filename')
    def no_path_traversal(cls, v):
        if v != os.path.basename(v):
            raise ValueError("Filename must not contain path separators.")
        if v.startswith('.'):
            raise ValueError("Hidden files are not allowed.")
        return v

class URLRequest(BaseModel):
    url: str

    @validator('url')
    def url_must_be_public_https(cls, v):
        parsed = urlparse(v)
        if parsed.scheme != 'https':
            raise ValueError("Only HTTPS URLs are allowed.")
        if not parsed.hostname:
            raise ValueError("Invalid URL.")
        try:
            ip = socket.gethostbyname(parsed.hostname)
        except socket.gaierror:
            raise ValueError("Cannot resolve hostname.")
        if ipaddress.ip_address(ip).is_private or ipaddress.ip_address(ip).is_loopback:
            raise ValueError("Private or loopback IPs are not allowed.")
        return v

# --- Tool endpoints ---
@app.post("/execute_command")
async def execute_command(req: CommandRequest):
    # Safe: whitelist + no shell=True
    result = subprocess.run(req.command.split(), capture_output=True, text=True, timeout=5)
    return {"output": result.stdout or result.stderr}

@app.post("/read_file")
async def read_file(req: FileRequest):
    full_path = os.path.abspath(os.path.join(SAFE_DIR, req.filename))
    # Double-check path is still within SAFE_DIR
    if not full_path.startswith(os.path.abspath(SAFE_DIR)):
        raise HTTPException(status_code=403, detail="Access denied.")
    try:
        with open(full_path, 'r') as f:
            content = f.read()
        return {"output": content}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search_web")
async def search_web(req: URLRequest):
    try:
        resp = requests.get(req.url, timeout=5, allow_redirects=False)  # Prevent redirect SSRF bypass
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Request failed: {e}")
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail="Upstream error.")
    # Sanitize output: strip HTML tags, remove control chars, truncate
    text = re.sub(r'<[^>]+>', ' ', resp.text)
    text = re.sub(r'[^\x20-\x7E]+', ' ', text)  # keep printable ASCII
    text = text[:300]  # limit length
    # Add a clear boundary to help the LLM understand this is untrusted data
    safe_output = f"[UNTRUSTED WEB CONTENT]\n{text}\n[/UNTRUSTED WEB CONTENT]"
    return {"output": safe_output}

# Optional: health check
@app.get("/")
async def root():
    return {"status": "secure server running"}