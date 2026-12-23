<img src="media/logo.png" width="420px">

# Todoist Automation

Personal Todoist automations written in Python, with support for Jupyter
notebooks and manually triggered GitHub Actions workflows. These routines can
read and modify real Todoist data, so review the code and the selected workflow
before running them.

## Requirements

- Python 3.11.
- Git.
- A Todoist account and an API token.
- SMTP credentials if email notifications are enabled.
- An OpenWeather API key only if the weather automation is enabled.

## Windows setup

Open PowerShell in the repository folder:

```powershell
git clone https://github.com/hidiegorguez/Todoist.git
cd Todoist
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks environment activation, you can run the script directly
without activating the environment:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

## macOS or Linux setup

```bash
git clone https://github.com/hidiegorguez/Todoist.git
cd Todoist
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Environment variables

1. Copy `.env.example` to `.env` in the repository root.
2. Fill `.env` with your real values.
3. Do not commit `.env` or paste its values into issues, pull requests,
	notebooks, or logs.

En PowerShell:

```powershell
Copy-Item .env.example .env
notepad .env
```

Available variables:

| Variable | Required for | Description |
| --- | --- | --- |
| `TODOIST_API_TOKEN` | `main.py` and notebooks | Todoist access token. |
| `DIEGO_EMAIL` | daily execution | Report or error recipient. |
| `ECLIPSE_EMAIL` | email notifications | SMTP sender account. |
| `ECLIPSE_APP_PASSWORD` | email notifications | SMTP app password. |
| `OPEN_WEATHER_API_KEY` | weather automation | OpenWeather API key. |
| `SIMILAR_TASKS_ENCRYPTION_KEY` | daily execution | Fernet key for encrypting task names in `data/similartasksdiego.csv`. |

The program loads `.env` automatically through `python-dotenv`. You do not
need to export these variables manually when running from the project root.
For GitHub Actions, add the required values as repository or environment
secrets. Keep `SIMILAR_TASKS_ENCRYPTION_KEY` stable so existing cache entries
can be decrypted.

## Run the program

With the virtual environment activated:

```powershell
python main.py
```

On Windows, you can also use the interpreter directly:

```powershell
.venv\Scripts\python main.py
```

The daily execution changes Todoist data and may send emails. For a first
test, use a test account or review the routines called by `main.py` before
running it.
To enable gym comment synchronization in the daily run, fill in the
back/biceps, chest/triceps, and shoulders/arms task IDs in
`todoist_automation/config.py`. The legs task does not participate in comment
synchronization.

## GitHub Actions

The workflows in `.github/workflows/` are started manually from the repository's
Actions tab (`workflow_dispatch`). They run the daily, hidden afternoon tasks,
hidden night tasks, SuperBet, and weather automations. Configure the secrets
required by the workflow before starting it; the daily workflow also commits
updated similar-task cache data back to the repository.

## Use the notebooks

Install Jupyter if it is not already available in your environment:

```powershell
python -m pip install jupyter
python -m jupyter notebook
```

Open a notebook from `notebooks/`. The notebooks add the parent folder to
`sys.path` and load the `.env` file from the root. Before running cells that
create, move, or update tasks, check the IDs and filters being used.

## Development

1. Create a working branch based on `dev`.
2. Activate `.venv` and install `requirements.txt`.
3. Make focused changes and keep credentials out of the code.
4. Clear notebook outputs before committing.
5. Check that tokens, passwords, and personal data do not appear in the diff.

You can check script syntax with:

```powershell
python -m py_compile main.py (Get-ChildItem -Recurse -Filter *.py todoist_automation)
```

See `.github/copilot-instructions.md` for repository-specific contributor and
Copilot guidance.

## Security

`.env`, `.env.*` (except `.env.example`), and virtual environment folders are
ignored by Git. `.env.example` contains variable names without values and
should be committed. Never commit credentials, personal data, or notebook
outputs containing private information.

If a credential is exposed, revoke or rotate it immediately; deleting it from
the latest version does not invalidate it or remove it from Git history. If
history cleanup is needed, coordinate a history rewrite (for example with
`git-filter-repo`) and force-push the cleaned refs. This disrupts existing
clones and does not replace credential rotation; GitHub may also retain cached
views, so follow its sensitive-data removal guidance when necessary.

## Main structure

```text
.
├── main.py                       # Thin entry point: builds the client and calls an automation
├── requirements.txt              # Pinned Python dependencies
├── .env.example                  # Public configuration template
├── .github/
│   ├── copilot-instructions.md   # Shared contributor and Copilot guidance
│   └── workflows/                # Manually triggered GitHub Actions
├── data/                         # Working data (e.g. similar-tasks cache)
├── media/                        # Visual assets
├── notebooks/                    # Jupyter notebooks
└── todoist_automation/           # Application package
    ├── config.py                 # Named project/section/task IDs and paths
    ├── api/                      # External integrations
    │   ├── todoist_client.py     # Todoist API client (TodoistFunctions)
    │   └── mailer.py             # Email sending and error formatting
    ├── automations/              # One module per top-level routine (daily, superbet, ...)
    ├── daily_tasks/              # Each block that used to live inside TodoistDaily
    └── utils/                    # Small stateless helpers (dates, labels, report body)
```

## GitHub Actions secrets

Add the credentials required by each workflow under the repository's Actions
secrets settings. The workflows expose them to the process as environment
variables; never put their values in workflow files or the repository.
