# Break My Notes — Security Field Lab

A local security-learning app with six interactive chapters, a simple workspace, highlighted code to fix, and optional learner accounts that save chapter progress. Built with TypeScript, Python/Flask, and SQLite.

**The exercises are deliberately vulnerable. Run them only on your own computer with fictional data. Do not expose these development servers to the internet.** Publishing this source repository does not host the running app.

## Download

Clone the public repository:

```sh
git clone https://github.com/bradencwatkins/break-my-notes-lab.git
cd break-my-notes-lab
```

Or [download the ZIP](https://github.com/bradencwatkins/break-my-notes-lab/archive/refs/heads/main.zip), extract it, and open a terminal inside the extracted folder containing `run.py`. Git is optional when using the ZIP.

## Prerequisites

- Python 3.13, with pip and venv.
- Node.js 22, with npm.
- A modern browser and ports **5000** and **5001** available locally.

Tested on Windows with Python 3.13.9, Node.js 22.19.0, and npm 10.9.3. No Docker, paid account, API key, or external database is needed. The macOS/Linux commands below use the equivalent virtual-environment paths; they have not been tested on those operating systems.

## First-time setup: Windows / PowerShell

Run these commands from the project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
npm.cmd run build
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe run.py
```

No PowerShell activation script or execution-policy change is required. If your Python installation uses the `py` launcher, replace the first command with `py -3.13 -m venv .venv`.

## First-time setup: macOS / Linux

Run these commands from the project folder using Python 3.13:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci
npm run build
.venv/bin/python -m flask --app app init-db
.venv/bin/python run.py
```

If your system provides Python 3.13 specifically as `python3.13`, use that name in the first command. Some Linux distributions require their Python venv package to be installed first.

## Open the app

Go to **http://127.0.0.1:5000/labs** to see the chapter index. Choose a chapter, then **Use Alice** when asked for a lab role. Desktop puts the workspace in the middle and instructions on the right. On smaller screens, switch between **Workbench** and **Field Guide**. The left rail stays available and scrolls independently on short screens.

`run.py` starts two local servers:

| Address | Purpose |
| --- | --- |
| `http://127.0.0.1:5000` | Main lab, learner accounts, and instructions |
| `http://127.0.0.1:5001/shop` | Chapter 4's fictional Parcel shop |

Use the chapter's **Open demo shop** link to establish its fictional shop session. Keep the canonical `127.0.0.1` links rather than mixing them with `localhost`. Press **Ctrl+C** in the server terminal to stop both servers.

## Start again later

You only initialize the data and install dependencies once. From the project folder, run:

```powershell
# Windows
.\.venv\Scripts\python.exe run.py
```

```sh
# macOS / Linux
.venv/bin/python run.py
```

After editing Python or a template for a lesson, stop and restart `run.py`. After editing TypeScript, run `npm.cmd run build` on Windows or `npm run build` on macOS/Linux. The repository excludes generated JavaScript, so building the frontend is required after downloading.

## Lab roles versus learner accounts

- **Alice and Bob are fictional lab roles.** Select them with buttons; they need no username or password. Switching roles changes the exercise identity.
- **Learner accounts save progress.** Create your own account at `/account/register`, sign in at `/account/login`, and resume chapters from `/account`. Use a unique password of at least 12 characters.
- **Guest mode works too.** Guest progress stays in the browser. Signed-in progress is stored in a separate local SQLite database and can be resumed from another browser on this same server. This is not cloud synchronization.
- **The identities are independent.** Changing lab roles does not sign out the learner. Learner sign-out does not erase saved progress or clear the selected lab role.

Progress records your place in the instructions, not proof that a security fix passed. The chapter verifiers check behavior separately.

## Chapters

| Chapter | Exercise | Guide |
| --- | --- | --- |
| 1 | Object authorization: keep Alice out of Bob's record | [Access control](labs/lab1.md) |
| 2 | SQL injection: separate search values from SQL instructions | [SQL injection](labs/lab2.md) |
| 3 | Stored XSS: display saved messages as text | [Stored XSS](labs/lab3.md) |
| 4 | The free gift trap: stop a forged shipping-address change | [CSRF](labs/lab4.md) |
| 5 | Session expiry: reject an old signed demo token | [Session expiry](labs/lab5.md) |
| 6 | Log integrity: detect edits to a signed fictional event | [Log integrity](labs/lab6.md) |

In each chapter, reproduce the behavior locally, inspect the highlighted source, edit the file in your editor, restart the servers, and repeat the original action. **Why this fix works** expands beneath each source snippet.

Some in-app terminal examples use Windows paths. On macOS/Linux, replace `.venv\Scripts\python.exe` with `.venv/bin/python`.

The last instruction step links onward to the next lab or back to the chapter index. This navigation saves your instruction position; it does not mark a security check as passed. Code previews remain read-only, with a copy control and highlighted edit targets.

## Run the checks

Use your environment's Python executable. On Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s checks -p "test_*.py" -v
.\.venv\Scripts\python.exe -m checks.check_lab1 --baseline
```

On macOS/Linux:

```sh
.venv/bin/python -m unittest discover -s checks -p 'test_*.py' -v
.venv/bin/python -m checks.check_lab1 --baseline
```

Replace `check_lab1` with `check_lab2` through `check_lab6` for another chapter. `--baseline` confirms the intended vulnerability exists; **it is not a security pass**. After applying your repair, run the chapter checker **without** `--baseline`. It should then pass while normal use still works. On the original version, that security check is expected to fail.

The checks use temporary databases, not your saved progress. XSS and CSRF command-line checks inspect HTTP/HTML behavior; collect browser evidence for actual execution and browser policy behavior.

## Local data and resets

The app creates its databases and a random session key in `instance/` on your computer. These files, learner accounts, passwords, progress, virtual environments, and `node_modules` are not included in the public source repository. The running app does not call external services; the initial package-install commands download dependencies.

To deliberately replace the fictional Lab 1 notes/users:

```powershell
# Windows
.\.venv\Scripts\python.exe -m flask --app app init-db --reset
```

```sh
# macOS / Linux
.venv/bin/python -m flask --app app init-db --reset
```

This does not revert your code, delete learner accounts, or clear saved progress. Chapter 3 and Chapter 4 have their own message/address reset controls. Download a fresh copy if you want the original source baseline alongside your repaired version.

## Troubleshooting

- **No JavaScript or missing instructions:** run `npm ci` and `npm run build` (`npm.cmd` on Windows), then refresh.
- **PowerShell blocks npm.ps1:** use the documented `npm.cmd` commands. No execution-policy change is needed.
- **Port already in use:** stop the other program or earlier copy using 5000/5001, then start one copy of `run.py`.
- **Chapter 4 shop won't open:** use `run.py`; `flask run` alone does not start the second server. Follow the shop link from Chapter 4.
- **init-db says data already exists:** skip initialization when restarting. Use `--reset` only when you intend to replace the fictional fixtures.
- **A Python change seems ignored:** restart `run.py`. Debug/reload mode is deliberately disabled.

See [the security design](docs/security-design.md) for defenses, lesson boundaries, and limitations. This is a local teaching project, not a production authentication service.

See [the design notes](docs/design-notes.md) for the cyberpunk workbench's layout and accessibility decisions. Chakra Petch and IBM Plex Sans are self-hosted under their included SIL Open Font Licenses in `app/static/fonts/`; the browser does not contact a font CDN.
