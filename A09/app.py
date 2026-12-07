import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

import requests
from chembl_webresource_client.new_client import new_client
from flask import Flask, jsonify, render_template, request, url_for


APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
GENERATED_DIR = APP_DIR / "static" / "generated"
MAX_SMILES_LENGTH = 500
COMMAND_TIMEOUT_SECONDS = 90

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


def find_babel_include_dir():
    candidates = []
    configured_dir = os.environ.get("BABEL_DATADIR")
    if configured_dir:
        candidates.append(Path(configured_dir))

    obabel_path = shutil.which(os.environ.get("OBABEL_BIN", "obabel"))
    if obabel_path:
        obabel_dir = Path(obabel_path).resolve().parent
        candidates.extend([obabel_dir / "data", obabel_dir.parent / "data"])

    candidates.extend(
        [
            Path("/usr/share/openbabel"),
            Path("/usr/local/share/openbabel"),
            ROOT_DIR / "A07",
        ]
    )

    for candidate in candidates:
        if (candidate / "babel_povray3.inc").is_file():
            return candidate
        if candidate.is_dir():
            for include_file in candidate.glob("*/babel_povray3.inc"):
                return include_file.parent
    return None


def generate_structure_image(smiles):
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    image_name = f"{uuid4().hex}.png"
    image_path = GENERATED_DIR / image_name
    obabel = os.environ.get("OBABEL_BIN", "obabel")
    povray = os.environ.get("POVRAY_BIN", "povray")

    try:
        with tempfile.TemporaryDirectory(prefix="chembl-structure-") as work_dir:
            work_path = Path(work_dir)
            smiles_path = work_path / "molecule.smi"
            scene_path = work_path / "molecule.pov"
            smiles_path.write_text(f"{smiles} molecule\n", encoding="utf-8")

            subprocess.run(
                [
                    obabel,
                    str(smiles_path),
                    "-O",
                    str(scene_path),
                    "--gen3D",
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=COMMAND_TIMEOUT_SECONDS,
            )
            if not scene_path.is_file():
                raise RuntimeError("Open Babel did not create a POV-Ray scene.")

            povray_command = [
                povray,
                f"+I{scene_path}",
                f"+O{image_path}",
                "+W900",
                "+H700",
                "+FN",
                "-D",
            ]
            include_dir = find_babel_include_dir()
            if include_dir:
                povray_command.append(f"+L{include_dir}")

            subprocess.run(
                povray_command,
                check=True,
                capture_output=True,
                text=True,
                timeout=COMMAND_TIMEOUT_SECONDS,
            )

            if not image_path.is_file() or image_path.stat().st_size == 0:
                raise RuntimeError("POV-Ray did not create a molecule image.")
    except (OSError, subprocess.SubprocessError, RuntimeError):
        if image_path.exists():
            image_path.unlink()
        raise

    return image_name


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/api/search")
def search():
    if not request.is_json:
        return jsonify(error="Send the search as a JSON request."), 415

    payload = request.get_json(silent=True)
    smiles = payload.get("smiles") if isinstance(payload, dict) else None
    if not isinstance(smiles, str) or not smiles.strip():
        return jsonify(error="Enter a SMILES structure to search."), 400

    smiles = smiles.strip()
    if len(smiles) > MAX_SMILES_LENGTH or "\n" in smiles or "\r" in smiles:
        return jsonify(error="Enter a single SMILES structure of at most 500 characters."), 400

    try:
        compound = find_compound(smiles)
    except requests.RequestException:
        app.logger.exception("The ChEMBL request failed.")
        return jsonify(error="ChEMBL could not be reached. Please try again later."), 502

    if compound is None:
        return jsonify(error="No exact canonical SMILES match was found in ChEMBL."), 404

    structures = compound.get("molecule_structures") or {}
    properties = compound.get("molecule_properties") or {}
    canonical_smiles = structures.get("canonical_smiles") or smiles

    try:
        image_name = generate_structure_image(canonical_smiles)
    except FileNotFoundError:
        app.logger.exception("Open Babel or POV-Ray is not installed or not on PATH.")
        return jsonify(error="Molecule rendering tools are unavailable on the server."), 503
    except subprocess.TimeoutExpired:
        app.logger.exception("Molecule rendering timed out.")
        return jsonify(error="Molecule rendering timed out. Please try again."), 504
    except (subprocess.CalledProcessError, RuntimeError, OSError):
        app.logger.exception("Molecule image generation failed.")
        return jsonify(error="The molecule image could not be generated."), 500

    return jsonify(
        compound={
            "chembl_id": compound.get("molecule_chembl_id"),
            "name": compound.get("pref_name"),
            "canonical_smiles": canonical_smiles,
            "formula": properties.get("full_molformula"),
            "molecular_weight": properties.get("full_mwt"),
            "max_phase": compound.get("max_phase"),
            "first_approval": compound.get("first_approval"),
        },
        image_url=url_for("static", filename=f"generated/{image_name}"),
    )


if __name__ == "__main__":
    app.run(debug=False)
