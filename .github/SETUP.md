# Developer Setup Guide

Quick setup instructions for cloning and running the Adventurer Sheet bot on a new machine.

---

## Prerequisites

- Git with SSH keys configured for GitHub
- Docker (for local PostgreSQL database)
- A terminal (bash or zsh)
- Your Discord bot token (from [discord.com/developers](https://discord.com/developers))

---

## macOS Setup (with Homebrew)

```bash
# 1. Clone the repo
git clone git@github.com:SiKing/adventurer-sheet.git
cd adventurer-sheet

# 2. Install pyenv and xz (for lzma support)
brew install pyenv xz

# 3. Add pyenv to your shell (add to ~/.bash_profile or ~/.zshrc)
cat >> ~/.bash_profile << 'EOF'

# pyenv
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
EOF
source ~/.bash_profile

# 4. Install Python 3.12 and create venv
pyenv install 3.12
pyenv local 3.12
python -m venv .venv
source .venv/bin/activate

# 5. Install dependencies
pip install -r requirements.txt -r requirements-dev.txt

# 6. Create .env with your bot token
cp .env.example .env
# Edit .env and paste your DISCORD_TOKEN

# 7. Start local PostgreSQL
docker compose up -d

# 8. Run tests
pytest -v

# 9. Run the bot
cd src
python -m bot
```

---

## Linux Setup (without Homebrew)

```bash
# 1. Clone the repo
git clone git@github.com:SiKing/adventurer-sheet.git
cd adventurer-sheet

# 2. Install pyenv (installs to ~/.pyenv, no admin needed)
curl https://pyenv.run | bash

# 3. Add pyenv to your shell (add to ~/.bashrc or ~/.zshrc)
cat >> ~/.bashrc << 'EOF'

# pyenv
export PYENV_ROOT="$HOME/.pyenv"
[[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)"
EOF
source ~/.bashrc

# 4. Install Python build dependencies (requires sudo)
#    Ubuntu/Debian:
sudo apt update && sudo apt install -y make build-essential libssl-dev \
  zlib1g-dev libbz2-dev libreadline-dev libsqlite3-dev wget curl llvm \
  libncursesw5-dev xz-utils tk-dev libxml2-dev libxmlsec1-dev libffi-dev liblzma-dev
#    Fedora/RHEL:
# sudo dnf install -y make gcc zlib-devel bzip2 bzip2-devel readline-devel \
#   sqlite sqlite-devel openssl-devel tk-devel libffi-devel xz-devel

# 5. Install Python 3.12 and create venv
pyenv install 3.12
pyenv local 3.12
python -m venv .venv
source .venv/bin/activate

# 6. Install dependencies
pip install -r requirements.txt -r requirements-dev.txt

# 7. Create .env with your bot token
cp .env.example .env
nano .env   # paste your DISCORD_TOKEN

# 8. Start local PostgreSQL
docker compose up -d

# 9. Run tests
pytest -v

# 10. Run the bot
cd src
python -m bot
```

### No sudo? Skip pyenv entirely

If Python 3.12+ is already installed on your system:

```bash
# Check what's available
python3 --version
python3.12 --version

# If 3.12+ exists, skip pyenv and go straight to:
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
```

---

## Verification Checklist

After setup, verify everything works:

- [ ] `python --version` → Python 3.12.x
- [ ] `which python` → points to `.venv/bin/python`
- [ ] `pip list | grep discord` → discord.py installed
- [ ] `docker compose ps` → postgres container is running
- [ ] `pytest -v` → all tests pass
- [ ] `ruff check src/ tests/` → no lint errors
- [ ] Bot comes online in Discord when you run `cd src && python -m bot`
- [ ] `/about` command responds

---

## Railway Postgres Provisioning (Production)

1. Open the [Railway dashboard](https://railway.app/dashboard) → your `adventurer-sheet` project
2. Click **"+ New"** → **"Database"** → **"Add PostgreSQL"**
3. Railway creates a Postgres instance and auto-injects `DATABASE_URL` into your service's environment variables
4. Verify in the **Variables** tab: `DATABASE_URL` should show `postgresql://...`
5. Redeploy the service — `config.py` auto-rewrites `postgresql://` to `postgresql+asyncpg://`
6. Check Railway logs: should show `Database: postgresql+asyncpg://...`

> **Note:** If migrating from an earlier SQLite deployment, remove the Railway Volume
> that was mounted at `/data` — it is no longer needed.

---

## Backup & Restore Setup

Database backups are stored as gzipped SQL dumps in GitHub Releases (see
ADR-010). Backups run automatically once a month via GitHub Actions, and can
also be run manually — either through GitHub Actions or from your local
machine.

### Prerequisites

- `pg_dump` / `psql` client tools installed locally (matching the Postgres
  major version used in production; PostgreSQL 18 client recommended)
- A GitHub Personal Access Token (PAT) with `repo` scope (for local use) or
  the default `GITHUB_TOKEN` (already available in GitHub Actions)

### GitHub Actions secret (one-time setup)

The `.github/workflows/backup.yml` workflow needs the production database
connection string:

1. Open the repo on GitHub → **Settings** → **Secrets and variables** →
   **Actions**
2. Click **"New repository secret"**
3. Name: `PROD_DATABASE_URL`
   Value: the Railway PostgreSQL connection URL (`postgresql://...`)
4. `GITHUB_TOKEN` does **not** need to be added manually — GitHub Actions
   provides it automatically, and the workflow already has
   `permissions: contents: write` to create releases.

### Running a backup manually

**Via GitHub Actions:** Go to the **Actions** tab → **Database Backup**
workflow → **Run workflow**.

**Locally:**

```bash
export DATABASE_URL="postgresql://bot:bot@localhost:5432/adventurer_sheet"
export GITHUB_TOKEN="<your-personal-access-token>"
export GITHUB_REPOSITORY="SiKing/adventurer-sheet"

python scripts/backup.py
```

### Restoring a backup

```bash
export DATABASE_URL="postgresql://bot:bot@localhost:5432/adventurer_sheet"
export GITHUB_TOKEN="<your-personal-access-token>"
export GITHUB_REPOSITORY="SiKing/adventurer-sheet"

# List available backups
python scripts/restore.py

# Restore a specific backup
python scripts/restore.py backup-2026-05-01T12-00-00.sql.gz
```

> **Warning:** Restoring runs `psql` against `DATABASE_URL` with `--clean
> --if-exists` semantics baked into the dump — existing tables will be
> dropped and recreated. Never point `DATABASE_URL` at production unless you
> intend to overwrite it.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `pyenv: command not found` | Restart your terminal or re-source your shell config |
| `ModuleNotFoundError: No module named '_lzma'` | Install `xz` (macOS: `brew install xz`) or `liblzma-dev` (Linux) then reinstall Python: `pyenv uninstall 3.12.x && pyenv install 3.12` |
| `Cannot connect to host discord.com` | Network/firewall is blocking Discord — try a different network |
| `/hello` doesn't appear in Discord | Slash commands can take up to 1 hour to sync globally. Wait and retry |
| `RuntimeError: DISCORD_TOKEN is not set` | Make sure `.env` exists in the project root with `DISCORD_TOKEN=your-token` |
| `connection refused` on port 5432 | Run `docker compose up -d` to start local PostgreSQL |
| Tests fail with `asyncpg` connection errors | Ensure Postgres is running: `docker compose ps` |
| `pg_dump: command not found` | Install the PostgreSQL client tools locally (e.g. `sudo apt install postgresql-client-18` or `brew install postgresql@18`) |
| `scripts/backup.py` exits with `GITHUB_TOKEN is not set` | Export a GitHub PAT with `repo` scope, or run the backup via the **Actions** tab instead |
| Backup workflow fails with `pg_dump: server version mismatch` | The workflow's installed client major version must match (or exceed) the Railway Postgres server version — update the version pinned in `backup.yml` |

