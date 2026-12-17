# Day 1 — Environment and Git checkpoint

**Date:** 17 December 2026  
**Owner:** Member 1  
**Status:** Initial check recorded; follow-up checks remain outstanding.

## 1. What the Git fetch output means

Command:

```bash
git fetch origin main
```

Output:

```text
From https://github.com/msvignesh-25/WarmReach
 * branch            main       -> FETCH_HEAD
```

This confirms Git contacted the remote and fetched the remote `main` reference into `FETCH_HEAD`. **It does not prove that the repository contains only one commit.** It also does not push local changes.

Check the remote history:

```bash
git log --oneline --decorate origin/main
git rev-list --count origin/main
git log --oneline --decorate --graph --all -15
git status
```

If `git rev-list --count origin/main` returns `1`, remote `main` currently has one commit reachable from that branch.

## 2. Member 1's reported environment

```text
git version 2.56.1.windows.2
Python 3.12.10
bash: node: command not found
bash: npm: command not found
Docker version 29.10.1, build c48360f
bash: aws: command not found
```

| Tool | Interpretation | Action |
|---|---|---|
| Git | Installed | No action now |
| Python | Python 3.12.10 responds | Check pip; create virtual environment |
| Node.js/npm | Not found or not on PATH | Member 2 needs Node.js LTS and npm |
| Docker | CLI responds | Test daemon with `docker run --rm hello-world` if needed |
| AWS CLI | Not found or not on PATH | Install before CLI-based deployment; not a blocker for local Day 1 Python work |

A successful `docker --version` only verifies the CLI. It does not prove the Docker engine is running.

## 3. Install Node.js and npm (Windows)

Official download: https://nodejs.org/en/download

1. Download the current LTS Windows installer (normally x64 for a 64-bit Windows laptop).
2. Run the installer using standard options; keep the option to add Node.js to PATH enabled.
3. Close all Git Bash windows and open a new one.
4. Verify:

```bash
node --version
npm --version
```

Both commands should print version numbers. If not, restart the terminal/Windows and recheck PATH.

Member 2 must verify this on the laptop used for frontend development. Member 1 does not need Node.js to begin local Python backend work.

## 4. Install AWS CLI v2 (Windows)

Official instructions: https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html  
Official MSI: https://awscli.amazonaws.com/AWSCLIV2.msi

1. Download and run the official MSI.
2. Reopen Git Bash.
3. Verify:

```bash
aws --version
```

Do not create root-user access keys. Do not run `aws configure` with root credentials. CLI authentication must use an appropriately scoped identity/role. AWS CLI is not required for the first local Python API exercise.

## 5. Prepare Python

From the repository root:

```bash
python --version
python -m pip --version
python -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
```

The prompt should normally show `(.venv)`. Verify:

```bash
python --version
which python
```

Keep `.venv/` ignored by `.gitignore`; never commit it.

## 6. Verify Docker (optional)

If Docker Desktop is installed and running:

```bash
docker run --rm hello-world
```

A successful run prints a message confirming that Docker can run a test container. If the daemon is unavailable, open Docker Desktop and wait for its engine to start. Docker is optional for the initial local Python backend.

## 7. Day 1 order

1. Verify Git history and clean working tree.
2. Check pip and prepare Python virtual environment.
3. Agree and record the API contract with all four members.
4. Implement and test the local Python request workflow.
5. Member 2 installs Node.js/npm and creates the React frontend.
6. Member 3 independently checks Bedrock model access, region, permissions and cost.
7. Member 4 prepares synthetic records and matching test cases.
8. Integrate components after the shared contract is agreed.

## 8. Outstanding checks

- [ ] Remote commit count checked.
- [ ] Local working tree checked.
- [ ] pip works.
- [ ] Python virtual environment created and activated.
- [ ] Member 2 has Node.js/npm installed and verified.
- [ ] Docker daemon test completed if Docker is needed.
- [ ] AWS CLI v2 installed on deployment operator's laptop before CLI deployment.
- [ ] API contract explicitly agreed by all four members.
