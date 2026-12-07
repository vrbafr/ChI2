# A08 — ChEMBL SMILES search

This Flask application accepts a SMILES structure, searches the ChEMBL
database for an exact match against its canonical-SMILES field, and displays
the first matching compound. The result includes its ChEMBL ID, preferred
name, canonical SMILES, molecular formula, molecular weight, maximum clinical
phase, and first approval year. The application uses the official ChEMBL
Python webresource client and requires an internet connection to query ChEMBL.

## Clone the repository

```powershell
git clone https://github.com/vrbafr/ChI2.git
cd ChI2
```

## Create a virtual environment and install dependencies

Run these commands from the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r A08\requirements.txt
```

## Run the application

```powershell
python A08\app.py
```

Open the address printed by Flask (normally <http://127.0.0.1:5000>) in a web
browser. To stop the server, press `Ctrl+C` in the terminal.

## Use the web page

Enter a canonical SMILES string in the input field and select **Search**. For
example, `CC(=O)O` searches for acetic acid. The first matching ChEMBL
compound's details are displayed below the form. You can enter another SMILES
on the same page for a new search. Searches use exact canonical-SMILES
matching, so equivalent structures written in a different SMILES form may not
match.

To run the tests from the repository root:

```powershell
python -m unittest discover -s A08 -v
```

## Example result text: Acetic acid (`CC(=O)O`)

First matching compound

**ACETIC ACID**

- ChEMBL ID: CHEMBL539
- Canonical SMILES: CC(=O)O
- Molecular formula: C2H4O2
- Molecular weight: 60.05 g/mol
- Maximum clinical phase: 4.0
- First approval: 1982
