# Java Practice Lab

A local Java practice workspace with a React/Vite frontend and a FastAPI
backend. Write Java code in the browser and upload a single `.java` file to a
configured GitHub repository.

## Prerequisites

- **Node.js 18 or newer** and npm.
- **Python 3.10 or newer**.
- A GitHub account and a fine-grained personal access token to use uploads.

The backend binds to `127.0.0.1:8000` and the frontend to
`localhost:5173`. This is a local development app, not a production deployment.

## Initial setup

### Windows (PowerShell)

From the project root:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm --prefix frontend install
```

### macOS / Linux

From the project root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix frontend install
```

## Start the application

Start both servers with the helper script:

- **Windows:** double-click `start.bat` or run `.\start.bat` from PowerShell.
  Open [http://localhost:5173](http://localhost:5173), then double-click
  `end.bat` when you want to stop both servers.
- **macOS / Linux:** run `bash ./start.sh` from the project root. Press
  **Ctrl+C** to stop both servers.

The scripts expect Python dependencies and `frontend/node_modules` to have
been installed as described above. They open the backend and frontend in
separate terminals (Windows) or run both in the current terminal (macOS/Linux).

Alternatively, start each server yourself in separate terminals.
If you started them manually, stop each one with **Ctrl+C** in its terminal.

Backend:

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

```bash
cd backend
../.venv/bin/python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Frontend, from the project root:

```bash
npm --prefix frontend run dev -- --host localhost
```

Open [http://localhost:5173](http://localhost:5173). The backend health check
is at [http://localhost:8000/health](http://localhost:8000/health), and the
interactive API documentation is at [http://localhost:8000/docs](http://localhost:8000/docs).

## Create a GitHub token

1. In GitHub, open **Settings → Developer settings → Personal access tokens →
   Fine-grained tokens → Generate new token**.
2. Select the resource owner and restrict repository access to the repository
   you want to use.
3. Under **Repository permissions**, set **Contents** to **Read and write**.
   GitHub grants the required Metadata read permission automatically.
4. Generate the token, copy it, then enter it in Java Practice Lab's setup
   form. The backend validates repository and branch access before saving it.

The token is stored locally in `backend/data/settings.json` in plaintext so
the local backend can use it. The file is ignored by Git; do not share or
commit it. The settings API returns only a masked token.

## Typical workflow

1. Configure the GitHub username, repository, branch, and token in the setup
   form.
2. Paste or edit Java code in the editor. The editor contents are saved in this
   browser's local storage.
3. Select **Upload to GitHub**, review the suggested filename and enter a
   commit message. Confirm an overwrite if the selected `.java` file already
   exists.
4. Open **GitHub files** to browse the repository root. Deleting a file
   requires confirmation and creates a GitHub commit with the entered message.
5. Use **Change settings** in the header to change repositories or branches.
   Leaving the token field empty keeps the saved token.

Uploads write one `.java` file with the selected filename to the configured
repository's root. See [backend/README.md](backend/README.md) for API request
examples.

## Troubleshooting

### Browser reports a CORS error or cannot reach the backend

- Start the backend on port `8000` and the Vite frontend on port `5173`.
- Open the UI using **`http://localhost:5173`**, not
  `http://127.0.0.1:5173`. The backend allows the exact `localhost:5173`
  origin.
- Check [http://localhost:8000/health](http://localhost:8000/health). If the
  port is already in use, stop the other process or configure both the
  frontend API URL and backend CORS settings consistently.

### GitHub returns 401 or rejects the token

Create or update a fine-grained token with access to the selected repository
and **Contents: Read and write** permission. Check that the token has not
expired and that its resource owner/repository selection is correct. Enter
the new token in **Change settings**; an empty field intentionally reuses the
currently saved token.

### Upload says the file already exists

The upload endpoint returns a conflict rather than silently replacing a file.
Choose **Update** in the confirmation prompt to replace the existing file.

## Known limitations

- This app is designed for local development and has no user authentication.
  Keep the backend bound to loopback; do not expose it to an untrusted network.
- The app uploads one `.java` file to the repository root and can list or
  delete files there. GitHub records each deletion as a commit. The app does
  not compile or execute code, manage subfolders, or create branches.
- GitHub credentials are stored in plaintext in the local settings file.
  Browser editor contents are stored in local storage for that browser
  profile, not in the backend.
