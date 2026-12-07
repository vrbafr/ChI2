from flask import Flask, render_template, request
from chembl_webresource_client.new_client import new_client
import requests


app = Flask(__name__)


def find_compound(smiles):
    results = (
        new_client.molecule.filter(
            molecule_structures__canonical_smiles=smiles
        )
        .only(
            [
                "molecule_chembl_id",
                "pref_name",
                "molecule_structures",
                "molecule_properties",
                "first_approval",
                "max_phase",
            ]
        )
    )
    return next(iter(results), None)


@app.route("/", methods=["GET", "POST"])
def index():
    smiles = ""
    compound = None
    message = None
    message_type = None

    if request.method == "POST":
        smiles = request.form.get("smiles", "").strip()
        if not smiles:
            message = "Enter a SMILES structure to search."
            message_type = "error"
        else:
            try:
                compound = find_compound(smiles)
            except requests.RequestException:
                message = (
                    "ChEMBL could not be reached. Please try your search again "
                    "later."
                )
                message_type = "error"
            else:
                if compound is None:
                    message = "No exact canonical SMILES match was found in ChEMBL."
                    message_type = "not-found"

    return render_template(
        "index.html",
        smiles=smiles,
        compound=compound,
        message=message,
        message_type=message_type,
    )


if __name__ == "__main__":
    app.run(debug=False)
