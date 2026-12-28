"""
routes/workspace.py
Split-screen developer workspace:  left = the live website, right = project
files + code editor + terminal.  Open  http://localhost:5050/workspace

This is a LOCAL DEVELOPMENT TOOL. Because it can edit files and run commands it is
locked down:
  * it only answers requests that come from this computer (127.0.0.1 / ::1),
  * the Host header must be localhost (blocks DNS-rebinding tricks),
  * every API call needs a secret token that is generated once per install
    (saved in backend/.workspace_token) - other websites cannot read it,
  * all file access stays inside the project folder,
  * set ENABLE_WORKSPACE=0 in backend/.env to switch it off completely.
"""

import hmac
import os
import secrets
import subprocess

from flask import Blueprint, abort, current_app, jsonify, render_template, request

workspace_bp = Blueprint("workspace", __name__, url_prefix="/workspace")

HIDDEN_DIRS = {".git", ".idea", ".vscode", "venv", ".venv", "env", "__pycache__", "node_modules", ".pytest_cache"}
HIDDEN_FILES = {".workspace_token", ".DS_Store"}
MAX_FILE_BYTES = 1_000_000
MAX_OUTPUT_CHARS = 200_000
COMMAND_TIMEOUT = 60
LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]", "::1"}


# ------------------------------------------------------------------ security
def _token_path():
    return os.path.join(current_app.config["PROJECT_ROOT"], "backend", ".workspace_token")


def _token():
    path = _token_path()
    try:
        with open(path, "r", encoding="utf-8") as fh:
            value = fh.read().strip()
            if value:
                return value
    except OSError:
        pass
    value = secrets.token_urlsafe(32)
    try:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(value)
    except OSError:
        pass
    return value


@workspace_bp.before_request
def _guard():
    if not current_app.config.get("ENABLE_WORKSPACE"):
        abort(404)
    host = request.host or ""
    if host.startswith("["):                 # IPv6 literal such as [::1]:5000
        host = host.split("]")[0] + "]"
    else:
        host = host.split(":")[0]
    if request.remote_addr not in ("127.0.0.1", "::1") or host not in LOCAL_HOSTS:
        abort(404)
    if request.path != "/workspace" and request.path != "/workspace/":
        sent = request.headers.get("X-Workspace-Token", "")
        if not sent or not hmac.compare_digest(sent, _token()):
            abort(403)


def _root():
    return os.path.realpath(current_app.config["PROJECT_ROOT"])


def _safe(rel_path):
    """Resolve a project-relative path; refuse anything outside the project or hidden."""
    rel_path = (rel_path or "").replace("\\", "/").lstrip("/")
    full = os.path.realpath(os.path.join(_root(), rel_path))
    if os.path.commonpath([_root(), full]) != _root():
        abort(400, "Path is outside the project.")
    parts = set(os.path.relpath(full, _root()).replace("\\", "/").split("/"))
    if parts & HIDDEN_DIRS or os.path.basename(full) in HIDDEN_FILES:
        abort(400, "That path is hidden.")
    return full


# ------------------------------------------------------------------ page
@workspace_bp.route("/")
def index():
    return render_template("workspace.html", token=_token(), project=os.path.basename(_root()))


# ------------------------------------------------------------------ files api
@workspace_bp.route("/api/tree")
def tree():
    root = _root()
    entries = []
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in HIDDEN_DIRS)
        rel_dir = os.path.relpath(current, root).replace("\\", "/")
        if rel_dir != ".":
            entries.append({"path": rel_dir, "type": "dir"})
        for name in sorted(files):
            if name in HIDDEN_FILES or name.endswith((".pyc", ".pyo")):
                continue
            rel = name if rel_dir == "." else f"{rel_dir}/{name}"
            entries.append({"path": rel, "type": "file", "size": os.path.getsize(os.path.join(current, name))})
    return jsonify(entries=entries)


@workspace_bp.route("/api/file", methods=["GET"])
def read_file():
    full = _safe(request.args.get("path"))
    if not os.path.isfile(full):
        abort(404)
    if os.path.getsize(full) > MAX_FILE_BYTES:
        return jsonify(ok=False, message="File is larger than 1 MB, open it in your own editor."), 413
    with open(full, "rb") as fh:
        raw = fh.read()
    if b"\0" in raw:
        return jsonify(ok=False, message="This looks like a binary file, so it cannot be edited here."), 415
    return jsonify(ok=True, path=request.args.get("path"), content=raw.decode("utf-8", errors="replace"))


@workspace_bp.route("/api/file", methods=["POST"])
def write_file():
    data = request.get_json(silent=True) or {}
    full = _safe(data.get("path"))
    if os.path.isdir(full):
        abort(400)
    content = data.get("content", "")
    if len(content.encode("utf-8")) > MAX_FILE_BYTES:
        return jsonify(ok=False, message="File is too large to save here."), 413
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="") as fh:
        fh.write(content)
    return jsonify(ok=True, message=f"Saved {data.get('path')}")


@workspace_bp.route("/api/create", methods=["POST"])
def create():
    data = request.get_json(silent=True) or {}
    full = _safe(data.get("path"))
    if os.path.exists(full):
        return jsonify(ok=False, message="That name already exists."), 409
    if data.get("type") == "dir":
        os.makedirs(full)
    else:
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, "w", encoding="utf-8").close()
    return jsonify(ok=True)


# ------------------------------------------------------------------ terminal api
@workspace_bp.route("/api/run", methods=["POST"])
def run():
    data = request.get_json(silent=True) or {}
    command = (data.get("cmd") or "").strip()
    cwd_rel = data.get("cwd") or "."
    cwd = _safe(cwd_rel) if cwd_rel not in (".", "") else _root()
    if not os.path.isdir(cwd):
        cwd = _root()

    def rel(path):
        r = os.path.relpath(path, _root()).replace("\\", "/")
        return "." if r == "." else r

    if not command:
        return jsonify(output="", exit_code=0, cwd=rel(cwd))

    # `cd` is handled here because every command runs in its own process.
    if command == "cd" or command.startswith("cd "):
        target = command[2:].strip().strip('"\'') or "."
        new_dir = os.path.realpath(os.path.join(cwd, target)) if target != "~" else _root()
        inside = os.path.commonpath([_root(), new_dir]) == _root() if os.path.exists(new_dir) else False
        if not (inside and os.path.isdir(new_dir)):
            return jsonify(output=f"cd: cannot enter '{target}' (stay inside the project folder)\n", exit_code=1, cwd=rel(cwd))
        return jsonify(output="", exit_code=0, cwd=rel(new_dir))

    try:
        proc = subprocess.run(
            command, shell=True, cwd=cwd, capture_output=True, text=True,
            timeout=COMMAND_TIMEOUT, encoding="utf-8", errors="replace",
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        partial = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        output = partial + f"\n[stopped after {COMMAND_TIMEOUT}s - long-running commands are not supported here]\n"
        code = 124
    if len(output) > MAX_OUTPUT_CHARS:
        output = output[:MAX_OUTPUT_CHARS] + "\n[output truncated]\n"
    return jsonify(output=output, exit_code=code, cwd=rel(cwd))
