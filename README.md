# FitOps DevOps Control Center

A **standalone DevOps platform** containing both:
1. A central GitHub Actions CI/CD workflow that validates a separately hosted application repository.
2. A monitoring dashboard that reads actual GitHub Actions runs, jobs, branches, pull requests, and deployments from the Control Center repository.

The FitOps application repositories do **not** need to contain CI/CD workflow files.

## Architecture
- ` .github/workflows/central-ci-cd.yml ` is the central pipeline.
- `backend/` is the FastAPI GitHub API integration.
- `frontend/` is the monitoring dashboard.
- The pipeline checks out the selected target repository into a temporary `target/` workspace, runs app tests and ML validation, performs Gitleaks/Bandit/Trivy scans, and builds a Docker image.
- Publishing and deployment are enabled for target ref `main`, with deployment only running when server secrets are configured.

## Run the dashboard locally
From this folder:
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
# Edit backend/.env. GITHUB_OWNER/GITHUB_REPO identify this Control Center repository.
uvicorn backend.main:app --reload --port 8001
```
Open http://localhost:8001

## GitHub setup
1. Create a separate GitHub repository for this Control Center and push this folder to its `main` branch.
2. In the Control Center repository, add these Actions secrets:
   - `TARGET_REPO_TOKEN`: fine-grained PAT with read access to the target application's contents.
   - `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`: Ubuntu server SSH details (optional until deployment is required).
   - `GHCR_READ_TOKEN`: token with package read permission for the deployment server.
3. In **Actions → FitOps Central CI-CD → Run workflow**, enter the target owner, repository, and branch/ref.
4. The pipeline runs code tests, ML validation, secret scanning, Bandit, Trivy and Docker build. A failure blocks publishing/deployment.
5. For `main`, successful validation publishes an image. If deployment secrets are configured, it deploys and performs `/api/health` check.

## Branch protection
Configure branch protection/rulesets in GitHub for the Control Center's `main` branch:
- Require pull requests before merging.
- Require the central workflow's required checks where applicable.
- Restrict direct pushes to `main`.

**Note:** GitHub branch protection is a repository setting; a workflow file cannot enforce it by itself. The central pipeline is manually dispatched in this starter. It is independent of the app repository and does not automatically receive app push events unless a GitHub App/webhook or external dispatcher is configured.

## Dashboard configuration
Set `GITHUB_OWNER`, `GITHUB_REPO`, and `GITHUB_TOKEN` in `backend/.env` to the **Control Center repository** so the dashboard displays its central pipeline runs. The UI polls GitHub every 20 seconds and links to GitHub for complete logs. The dashboard reports real GitHub data; it does not fabricate job statuses.

## Security and production notes
- Use a fine-grained token with minimum permissions.
- Do not commit `.env` or tokens.
- Add authentication and HTTPS before exposing the dashboard publicly.
- Trivy scans the checked-out target filesystem and dependencies; it is not a container-image scan in this version.
- CodeQL and a webhook receiver are not included in this standalone central workflow version.
- ZIP integrity and source structure are packaged; configure GitHub secrets, branch protection, and a server before attempting live deployment.
