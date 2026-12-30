# SwiftShip Recon — Deployment Guide (GitHub + Streamlit Community Cloud)

## 1. Local Execution (Reproducible)

```bash
cd ~/projects/swiftship-reconciliation
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt

# Initialize deterministic dataset & SQLite DB
.venv/bin/python -m src.pipeline

# Run full automated test suite
.venv/bin/python -m pytest -v

# Start Streamlit (optional: set admin token to unlock mutating controls)
export SWIFTSHIP_ADMIN_TOKEN="choose-a-strong-local-token"
.venv/bin/streamlit run app.py
```

## 2. Publishing Updates to GitHub

Before pushing, verify no local database files, secrets, or `.venv/` are tracked:

```bash
git status
git diff --stat
git add .gitignore .env.example .streamlit/config.toml requirements.txt README.md app.py ui/ src/ tests/ docs/
git commit -m "Add simulator, quarantine management, security hardening, and deployment config"
git push origin main
```

> Never commit `.env`, `.streamlit/secrets.toml`, or `*.db*` files.

## 3. Deploying to Streamlit Community Cloud

1. Go to [https://share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **New app** and select:
   - **Repository:** your public `swiftship-reconciliation` repo
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. Open **Advanced settings -> Secrets** and paste:
   ```toml
   SWIFTSHIP_ENV = "production"
   SWIFTSHIP_ADMIN_TOKEN = "replace-with-a-strong-random-token"
   SWIFTSHIP_MAX_UPLOAD_BYTES = "2097152"
   ```
   *(If `SWIFTSHIP_ADMIN_TOKEN` is omitted, the public read-only dashboard still works normally and privileged Simulator/Quarantine mutations stay safely locked.)*
4. Click **Deploy**.
5. On first boot, `app.py` automatically detects the missing SQLite DB, generates the deterministic synthetic seed dataset (`seed=42`), runs idempotent ingestion and reconciliation, and opens with zero local filesystem dependency.

## 4. Critical Limitation: Ephemeral SQLite Storage

Streamlit Community Cloud containers have **ephemeral local filesystems**. When a container restarts, sleeps, or redeploys:
- The baseline deterministic **seed dataset** is automatically regenerated cleanly from code.
- Any **simulated records**, **quarantine corrections**, or **audit log entries** made during that session are lost.

If durable multi-session production persistence is required, migrate `src/db.py` to an external managed database (e.g., PostgreSQL / Neon / Supabase) using `DATABASE_URL` stored in Secrets.
