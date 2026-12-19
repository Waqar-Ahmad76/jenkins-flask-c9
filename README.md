# Flask + PostgreSQL on Docker Compose, deployed with Jenkins CI/CD

A small Flask web app that counts page visits in PostgreSQL. Both run in Docker containers managed by Docker Compose on an AWS EC2 instance. Every push to this repo triggers a GitHub webhook, and Jenkins automatically pulls the code, rebuilds the image, redeploys the app and runs a smoke test.

Built as the Class 9 hands-on project in the **Plus W** IT training course at **Pak-Japan Centre**. The app started out deliberately broken, and the goal was to find and fix every bug by reading Docker's own error messages.

**Read LinkedIn Post [Here](https://lnkd.in/p/dmK4ARuR)**

## Architecture

```mermaid
flowchart LR
    Dev["Edit code on GitHub"] -->|"push"| GH["GitHub repo"]
    GH -->|"webhook"| J["Jenkins on EC2 host"]
    J -->|"git clone"| WS["Jenkins workspace"]
    J -->|"compose build and up"| DC["Docker Compose"]
    DC --> Web["flask-app container<br/>gunicorn on port 5000"]
    DC --> DB["flask-db container<br/>PostgreSQL 16"]
    DB --- Vol[("pgdata volume")]
    User["Browser"] -->|"port 5000"| Web
    Web -->|"host db"| DB
```

## Tech stack

| Layer | Tool |
|---|---|
| Cloud | AWS EC2 (Ubuntu) |
| App | Python 3.12, Flask, gunicorn |
| Database | PostgreSQL 16 (Alpine) |
| Containers | Docker, Docker Compose |
| CI/CD | Jenkins (LTS) + GitHub webhook |

## Project structure

```
.
├── app.py               # Flask app: "/" counts visits, "/health" returns status
├── requirements.txt     # Pinned Python dependencies
├── Dockerfile           # Builds the web image, runs as a non-root user
├── docker-compose.yml   # web + db services, named volume, healthcheck
├── Jenkinsfile          # CI/CD pipeline: prepare .env, build, deploy, smoke test
├── .env.example         # Template for the real .env (never committed)
├── .dockerignore        # Keeps .env and repo files out of the image
└── .gitignore           # Keeps .env and generated files out of Git
```

## How the pipeline works

1. A commit is pushed to `main` on GitHub.
2. GitHub sends a webhook to `http://<server>:8080/github-webhook/`.
3. Jenkins clones the latest code into its workspace.
4. **Prepare .env:** the real `.env` is stored in Jenkins as a *Secret file* credential and copied into the workspace only for the duration of the build.
5. **Build:** `docker compose build`
6. **Deploy:** `docker compose up -d` (the fixed project name `name: jenkins-flask-c9` means Jenkins updates the same containers and volume every time)
7. **Smoke Test:** retries `/health` until the app is ready, then requests `/` to prove the database connection works. `curl -f` makes the build fail on any HTTP error.
8. **Cleanup:** the `.env` copy is deleted from the workspace, whether the build passed or failed.

## Run it yourself

```bash
git clone https://github.com/Waqar-Ahmad76/jenkins-flask-c9.git
cd jenkins-flask-c9
cp .env.example .env      # then set your own password in .env
docker compose up -d --build
curl http://localhost:5000/
```

## Bugs I found and fixed

The starting code had eight planted bugs. I fixed them one at a time, rebuilding after every change to verify each fix.

| # | Where | Symptom (what Docker told me) | Root cause | Fix |
|---|---|---|---|---|
| 1 | Dockerfile `FROM` | `pull access denied ... repository does not exist or may require authorization` | Typo in the image name: `pyhton` | `FROM python:3.12-slim` |
| 2 | Dockerfile `COPY` | Build couldn't find the file to copy | Typo in the file name: `requirments.txt` | `COPY requirements.txt .` |
| 3 | Dockerfile `RUN pip` | `exit code: 1` on `pip install --upgrade pip==99.0.0` | That pip version doesn't exist | Removed the line (the base image already ships a working pip) |
| 4 | Dockerfile `USER` | `'/app/access.log' isn't writable [PermissionError 13]`, container exited | `/app` was created and owned by root, but the app runs as `appuser` | `RUN useradd --create-home appuser && chown -R appuser:appuser /app` before `USER appuser` |
| 5 | requirements.txt | `ModuleNotFoundError: No module named 'flask'`, worker failed to boot | Flask was never listed, so pip never installed it | Added `flask==3.1.2` |
| 6 | Dockerfile `CMD` | `curl: (56) Connection reset by peer` | gunicorn bound to `127.0.0.1`, which only accepts connections from inside the container | `--bind 0.0.0.0:5000` |
| 7 | Dockerfile `EXPOSE` + compose `ports` | Same connection reset | Docker forwarded traffic to port 8000, but the app listened on 5000 | `EXPOSE 5000` and `ports: "5000:5000"` |
| 8 | `.env` | `/` returned HTTP 500; logs showed `psycopg2.OperationalError ... "localhost" ... Connection refused` | Inside a container, `localhost` means the container itself, not the database container | `DB_HOST=db` (the Compose service name) |

### Environment issues I solved along the way

| Issue | Fix |
|---|---|
| EC2 instance had only ~1 GB RAM and no swap, which isn't enough for Jenkins plus two containers | Added a 2 GB swap file and made it permanent in `/etc/fstab` |
| Jenkins built-in node went offline: Free Temp Space (~450 MiB) was below the node monitor's threshold, so builds couldn't run | Lowered the threshold in *Manage Jenkins → Nodes → Configure Monitors* |

## How I verified it works

- `docker compose ps` shows both containers running and `flask-db` healthy.
- `curl http://localhost:5000/health` returns `{"status":"ok"}`.
- `curl http://localhost:5000/` returns the page, and the visit count increases on every request.
- **Persistence test:** the count was 9, I ran `docker compose down` (containers and network removed, volume kept), then `docker compose up -d`, and the count continued at 10.
- **CI/CD test:** editing `app.py` on GitHub started a Jenkins build automatically ("Started by GitHub push"), and the new version went live without touching the server.

## Security notes

- `.env` is never committed (`.gitignore`) and never baked into the image (`.dockerignore`). Jenkins receives it from its encrypted credentials store.
- The app container runs as a non-root user.
- PostgreSQL's port 5432 is not published or opened in the security group. Only the app can reach it, over Docker's private network.

## What I learned

- Reading errors bottom up: the root cause first, then the failing step, then the Dockerfile line.
- Build time vs run time: a successful build doesn't mean the app works.
- How layer caching works, and why `requirements.txt` is copied before the rest of the code.
- Container networking: `localhost` inside a container, `0.0.0.0` binding, port mapping, and service names as hostnames.
- Keeping secrets out of Git, out of images and out of CI logs.

## Acknowledgements

Thanks to **Plus W** and **Pak-Japan Centre**, and to my instructors [add names here], for the training and guidance.
