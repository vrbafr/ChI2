# A10 — ChEMBL 3D compound search with Playwright

This Flask application accepts a canonical SMILES structure, searches ChEMBL
for an exact match, renders the matching molecule as a PNG with Open Babel and
POV-Ray, and displays the compound details and image in the browser.
`tests/test_web.py` exercises the form and result page with Playwright. The
browser tests use a deterministic ChEMBL result and PNG renderer, so they do
not require internet access or external rendering programs; the running
application uses the real ChEMBL service and rendering programs.

## Clone the repository

Open PowerShell and run:

```powershell
git clone https://github.com/vrbafr/ChI2.git
cd ChI2
```

## Install Python and molecule-rendering applications

Install Python 3.10 or later. For a native Windows setup, install Open Babel
and POV-Ray:

```powershell
winget install --id PersistenceOfVisionRaytracer.POVRay --exact
```

## Create a virtual environment and install dependencies

From the repository root, run these commands in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r A10\requirements.txt
python -m pip install openbabel-wheel
python -m playwright install chromium
```

The Open Babel wheel includes `obabel.exe` and its data files. If these
executables are not on `PATH`, configure them in the activated environment
(adjust the path if the wheel installed them elsewhere):

```powershell
$env:OBABEL_BIN = (Resolve-Path .\.venv\Lib\site-packages\openbabel\bin\obabel.exe).Path
$env:BABEL_DATADIR = (Resolve-Path .\.venv\Lib\site-packages\openbabel\bin\data).Path
```

If POV-Ray is not on `PATH`, set `POVRAY_BIN` to its command-line executable.
The application also needs internet access to query ChEMBL.

On Ubuntu or Debian, the system rendering programs can be installed with:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip openbabel povray
```

On Linux, activate the environment with `source .venv/bin/activate` and install
`openbabel` using the system package manager instead of the Python wheel.

## Run the server

From the repository root:

```powershell
python A10\app.py
```

Open <http://127.0.0.1:5000>, enter a canonical SMILES structure such as
`CC(=O)O` (acetic acid), and select **Search**. The server queries ChEMBL and
returns the molecule details and rendered image.

## Record and run the browser tests

With the server running, Playwright Codegen can record the form interaction:

```powershell
python -m playwright codegen --target python http://127.0.0.1:5000
```

Use the opened browser to enter `CC(=O)O` and select **Search**. The resulting
locator operations are represented in `A10\tests\test_web.py` and were made
robust with accessible labels, explicit response checks, and assertions for
the returned compound and loaded PNG. Close the Codegen browser to finish
recording.

Stop the server, then run all A10 tests from the repository root:

```powershell
python -m pytest A10 -v
```

The Playwright tests start the Flask server on an available local port and
replace only the external ChEMBL lookup and molecule renderer with test
fixtures. They verify the SMILES submitted by the form, the returned compound
data, error handling for an unknown compound, and that the generated PNG is
served and displayed. `test_app.py` additionally checks the API and renderer
behavior.
