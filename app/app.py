"""Lab web app: login + file upload.

!!! INTENTIONALLY VULNERABLE (lab only) — never expose outside the isolated lab network !!!
- /login: SQL injection unless HARDENED=1 (see db.py)
- /upload: any file type unless HARDENED=1; nginx then runs uploaded .php files
  (victim/conf/nginx.conf) — together they allow a web shell (scenario 4).

Run with gunicorn:  gunicorn 'app:create_app()'
"""

import os
import secrets
from pathlib import Path

from flask import Flask, redirect, render_template, request, session, url_for
from flask.typing import ResponseReturnValue
from werkzeug.utils import secure_filename

import db

# Allowlist (not a blocklist): anything not listed is rejected, including
# .phtml, .php5, double extensions and names without an extension.
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "pdf"}


def is_allowed_upload(filename: str, hardened: bool) -> bool:
    """Vulnerable mode accepts everything; hardened mode only allowlisted extensions."""
    if not hardened:
        return True
    stem, dot, ext = filename.rpartition(".")
    return bool(dot) and bool(stem) and ext.lower() in ALLOWED_EXTENSIONS


def create_app(
    hardened: bool | None = None,
    db_path: str | None = None,
    upload_dir: str | None = None,
    admin_password: str | None = None,
) -> Flask:
    """Build the app; unset arguments come from the environment (HARDENED, APP_*)."""
    if hardened is None:
        hardened = os.environ.get("HARDENED", "0") == "1"
    db_path = db_path or os.environ.get("APP_DB", "/srv/app/data/app.db")
    upload_dir = upload_dir or os.environ.get("APP_UPLOAD_DIR", "/srv/app/uploads")
    admin_password = admin_password or os.environ["APP_ADMIN_PASSWORD"]

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    Path(upload_dir).mkdir(parents=True, exist_ok=True)
    db.init_db(db_path, admin_password)

    app = Flask(__name__)
    app.secret_key = os.environ.get("APP_SECRET_KEY") or secrets.token_hex(32)
    app.config.update(HARDENED=hardened, UPLOAD_DIR=upload_dir)

    @app.get("/")
    def home() -> ResponseReturnValue:
        if "user" not in session:
            return redirect(url_for("login"))
        return render_template("home.html", user=session["user"], hardened=hardened)

    @app.route("/login", methods=["GET", "POST"])
    def login() -> ResponseReturnValue:
        # Credentials come from the POST form, or from GET query params when present
        # (so a scanner like sqlmap can probe /login?username=..&password=..).
        if request.method == "GET" and not request.args.get("username"):
            return render_template("login.html", error=None)
        source = request.form if request.method == "POST" else request.args
        username = source.get("username", "")
        password = source.get("password", "")
        if db.check_login(username, password, hardened):
            session["user"] = username
            return redirect(url_for("home"))
        return render_template("login.html", error="Invalid credentials"), 401

    @app.route("/upload", methods=["GET", "POST"])
    def upload() -> ResponseReturnValue:
        if "user" not in session:
            return redirect(url_for("login"))
        if request.method == "GET":
            return render_template("upload.html", message=None)
        file = request.files.get("file")
        if file is None or not file.filename:
            return render_template("upload.html", message="No file"), 400
        name = secure_filename(file.filename)
        if not is_allowed_upload(name, hardened):
            return render_template("upload.html", message="File type not allowed"), 400
        file.save(Path(upload_dir) / name)
        return render_template("upload.html", message=f"Saved as /uploads/{name}"), 201

    return app
