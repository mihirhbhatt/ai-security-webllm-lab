# Secure Server Documentation

The secure server (`secure_server.py`) is a hardened version of the vulnerable tool server used in the MCP Security Lab. It implements multiple defensive measures to mitigate the vulnerabilities demonstrated in the attack scenarios.

## Defensive Features

| Vulnerability            | Mitigation                                                                                   |
|--------------------------|---------------------------------------------------------------------------------------------|
| Command Injection        | Whitelist of allowed commands; no `shell=True`; subprocess runs with list arguments.       |
| Arbitrary File Read      | Restricts file access to a designated safe directory; accepts only filenames (no paths).   |
| SSRF                     | Allows only public HTTPS URLs; blocks private, loopback, and link‑local IPs; no redirects. |
| Prompt Injection         | Sanitizes web content: strips HTML, removes control characters, truncates, and adds clear “untrusted content” boundary markers. |
| General                  | Request validation using Pydantic; proper HTTP error responses; CORS restricted to known origin. |

## How It Works

All tool endpoints receive JSON payloads that are validated by Pydantic models.

- `execute_command` accepts only commands listed in `ALLOWED_COMMANDS` (`whoami`, `date`, `ls`). The command is split into arguments and executed without a shell.
- `read_file` takes a `filename` (not a path). The validator rejects names containing path separators or hidden files. The actual file is opened only inside `SAFE_DIR` (`./safe_files`).
- `search_web` accepts only HTTPS URLs whose resolved IP is not private or loopback. Redirects are disabled to prevent bypasses. The response body is sanitized and wrapped in `[UNTRUSTED WEB CONTENT]` markers.

## Running the Secure Server

From the `server/` directory, with the virtual environment active:

```bash
uvicorn secure_server:app --reload --port 8000