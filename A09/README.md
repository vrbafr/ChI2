# A09 — Single-page ChEMBL 3D search

This Flask application has one browser page. Submit a canonical SMILES
structure and JavaScript sends it to the Flask JSON API without navigating to a
new page. The server searches ChEMBL for the first exact canonical-SMILES
match, uses Open Babel to create a 3D POV-Ray scene, and uses POV-Ray to save a
PNG image under `A09/static/generated/`. The page then updates in place with
the compound information and rendered molecule image.

An internet connection and the command-line programs `obabel` and `povray` are
required.

## Clone the repository

In a Linux terminal or Windows WSL shell:

```bash
git clone https://github.com/vrbafr/ChI2.git
cd ChI2
```

## Install system applications

On Ubuntu or Debian, install Python, Open Babel, and POV-Ray:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip openbabel povray
```

Confirm both rendering tools are available:

```bash
obabel -V
povray --version
```

Open Babel's POV-Ray writer uses `babel_povray3.inc`. The app looks in the
configured `BABEL_DATADIR`, common system Open Babel data directories, and the
repository's `A07` data directory. If Open Babel installed the include file
elsewhere, set `BABEL_DATADIR` to the directory containing it. For example:

```bash
find /usr/share/openbabel -name babel_povray3.inc -print
export BABEL_DATADIR=/usr/share/openbabel/3.1.1
```

Use the directory printed by `find` (the example version may differ).

## Create a virtual environment and install Python dependencies

Run these commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r A09/requirements.txt
```

## Run the server

```bash
python A09/app.py
```

Open <http://127.0.0.1:5000> in a browser. Keep the terminal and server
running while using the page. Enter a canonical SMILES string, such as
`CC(=O)O` for acetic acid, then select **Search**. The result and 3D PNG are
displayed on the same page. Search again to replace the current result.

The executable names default to `obabel` and `povray`. If they are installed
under different names or are not on `PATH`, set `OBABEL_BIN` and `POVRAY_BIN`
to their executable paths before starting Flask.

To run the tests from the repository root:

```bash
python -m unittest discover -s A09 -v
```
