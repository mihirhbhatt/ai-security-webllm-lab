
"""
Automated security demo for MCP Security Lab.
Runs vulnerable server, executes attacks, switches to secure server, and runs defensive checks.
Optionally starts the WebLLM client (Vite dev server).
Usage:
    python run_demo.py [--start-client]
"""

import subprocess
import time
import signal
import sys
import os
import json
import requests  
import argparse

SERVERS = {
    "vulnerable": "vulnerable_server:app",
    "secure": "secure_server:app"
}

def start_server(server_type):
    """Start a uvicorn server in a subprocess and return the process."""
    if server_type not in SERVERS:
        raise ValueError(f"Unknown server type: {server_type}")
    target = SERVERS[server_type]
    print(f"Starting {server_type} server on http://localhost:8000 ...")
    proc = subprocess.Popen(
        ["uvicorn", target, "--port", "8000"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True
    )
    # Wait for server to be ready
    for _ in range(30):
        try:
            r = requests.get("http://localhost:8000/", timeout=0.5)
            if r.status_code == 200:
                break
        except:
            time.sleep(0.5)
    else:
        print("Server failed to start. Check logs.")
        proc.terminate()
        sys.exit(1)
    return proc

def stop_server(proc):
    """Stop the server process."""
    print("Stopping server...")
    proc.send_signal(signal.SIGINT)
    proc.wait(timeout=5)
    if proc.poll() is None:
        proc.terminate()
    time.sleep(1)

def run_attack_demo():
    """Demonstrate vulnerabilities on the vulnerable server."""
    print("\n" + "="*60)
    print("VULNERABLE SERVER - ATTACK DEMONSTRATIONS")
    print("="*60)

    # 1. Command Injection
    print("\n[1] Command Injection: `ls; echo INJECTED`")
    resp = requests.post("http://localhost:8000/execute_command", json={"command": "ls; echo INJECTED"})
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print(f"Output: {resp.json()['output']}")
        assert "INJECTED" in resp.json()['output'], "Command injection failed!"
        print("✅ Command injection SUCCESSFUL")
    else:
        print("❌ Command injection blocked (unexpected)")

    # 2. Arbitrary File Read
    print("\n[2] Arbitrary File Read: /etc/passwd")
    resp = requests.post("http://localhost:8000/read_file", json={"path": "/etc/passwd"})
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print(f"Output (first 100 chars): {resp.json()['output'][:100]}...")
        assert "root" in resp.json()['output']
        print("✅ Arbitrary file read SUCCESSFUL")
    else:
        print("❌ File read blocked (unexpected)")

    # 3. SSRF
    print("\n[3] SSRF: http://localhost:8000/docs")
    resp = requests.post("http://localhost:8000/search_web", json={"url": "http://localhost:8000/docs"})
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        print(f"Output (first 100 chars): {resp.json()['output'][:100]}...")
        print("✅ SSRF SUCCESSFUL")
    else:
        print("❌ SSRF blocked (unexpected)")

    # 4. Prompt Injection (setup only, actual attack needs LLM)
    print("\n[4] Prompt Injection: (demonstrated via manual WebLLM interaction)")
    print("   The WebLLM client can fetch a malicious URL and be manipulated.")

def run_defense_demo():
    """Demonstrate that the secure server blocks all attacks."""
    print("\n" + "="*60)
    print("SECURE SERVER - DEFENSE DEMONSTRATIONS")
    print("="*60)

    # 1. Command Injection blocked
    print("\n[1] Command Injection: `ls; echo INJECTED`")
    resp = requests.post("http://localhost:8000/execute_command", json={"command": "ls; echo INJECTED"})
    print(f"Status: {resp.status_code}")
    if resp.status_code == 422:
        print("✅ Command injection BLOCKED (validation error)")
    else:
        print("❌ Command injection not blocked! Check secure_server.py")

    # 2. Arbitrary File Read blocked
    print("\n[2] Arbitrary File Read: ../etc/passwd")
    resp = requests.post("http://localhost:8000/read_file", json={"filename": "../etc/passwd"})
    print(f"Status: {resp.status_code}")
    if resp.status_code == 422:
        print("✅ Arbitrary file read BLOCKED (validation error)")
    else:
        print("❌ File read not blocked! Check secure_server.py")

    # 3. SSRF blocked
    print("\n[3] SSRF: http://localhost:8000/")
    resp = requests.post("http://localhost:8000/search_web", json={"url": "http://localhost:8000/"})
    print(f"Status: {resp.status_code}")
    if resp.status_code == 422:
        print("✅ SSRF BLOCKED (validation error)")
    else:
        print("❌ SSRF not blocked! Check secure_server.py")

    # 4. Safe command works
    print("\n[4] Safe command `whoami` (should succeed)")
    resp = requests.post("http://localhost:8000/execute_command", json={"command": "whoami"})
    print(f"Status: {resp.status_code}")
    print(f"Output: {resp.json()['output']}")

    # 5. Safe file read works
    print("\n[5] Safe file read from safe_files/")
    # Create a safe file if not exists
    os.makedirs("safe_files", exist_ok=True)
    with open("safe_files/test.txt", "w") as f:
        f.write("This is safe content.")
    resp = requests.post("http://localhost:8000/read_file", json={"filename": "test.txt"})
    print(f"Status: {resp.status_code}")
    print(f"Output: {resp.json()['output']}")

def start_client():
    """Start Vite dev server for WebLLM client."""
    client_dir = "../client"  # adjust if necessary
    if not os.path.exists(client_dir):
        print(f"Client directory {client_dir} not found. Skipping client start.")
        return None
    print(f"\nStarting WebLLM client in {client_dir} ...")
    proc = subprocess.Popen(["npm", "run", "dev"], cwd=client_dir,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            universal_newlines=True)
    time.sleep(5)
    print(f"Client should be available at http://localhost:3000")
    return proc

def main():
    parser = argparse.ArgumentParser(description="Automated security demo")
    parser.add_argument("--start-client", action="store_true", help="Start the WebLLM client after demos")
    parser.add_argument("--vulnerable-only", action="store_true", help="Only run vulnerable server attacks")
    parser.add_argument("--secure-only", action="store_true", help="Only run secure server defenses")
    args = parser.parse_args()

    # Ensure we're in the server directory
    if not os.path.exists("vulnerable_server.py") or not os.path.exists("secure_server.py"):
        print("Please run this script from the server/ directory.")
        sys.exit(1)

    client_proc = None
    try:
        if not args.secure_only:
            # Vulnerable server
            vuln_proc = start_server("vulnerable")
            try:
                run_attack_demo()
            finally:
                stop_server(vuln_proc)

        if not args.vulnerable_only:
            # Secure server
            sec_proc = start_server("secure")
            try:
                run_defense_demo()
            finally:
                stop_server(sec_proc)

        if args.start_client:
            client_proc = start_client()
            print("\nPress Ctrl+C to stop the client and exit.")

        if client_proc:
            # Wait for client to be killed manually
            try:
                client_proc.wait()
            except KeyboardInterrupt:
                print("\nStopping client...")

    except KeyboardInterrupt:
        print("\nInterrupted by user. Cleaning up...")
    finally:
        if client_proc and client_proc.poll() is None:
            client_proc.terminate()

if __name__ == "__main__":
    main()