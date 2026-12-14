import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from A10.app import app, generate_structure_image


COMPOUND = {
    "molecule_chembl_id": "CHEMBL539",
    "pref_name": "ACETIC ACID",
    "molecule_structures": {"canonical_smiles": "CC(=O)O"},
    "molecule_properties": {"full_molformula": "C2H4O2", "full_mwt": "60.05"},
    "max_phase": "4.0",
    "first_approval": 1982,
}


class CompoundSearchApiTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_homepage_is_the_single_application_page(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"search-form", response.data)
        self.assertIn(b"app.js", response.data)

    @patch("A10.app.generate_structure_image", return_value="rendered.png")
    @patch("A10.app.find_compound", return_value=COMPOUND)
    def test_search_returns_compound_and_image_url(self, find_compound, render_image):
        response = self.client.post(
            "/api/search",
            json={"smiles": "CC(=O)O"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["compound"]["chembl_id"], "CHEMBL539")
        self.assertEqual(response.json["compound"]["formula"], "C2H4O2")
        self.assertEqual(
            response.json["image_url"],
            "/static/generated/rendered.png",
        )
        find_compound.assert_called_once_with("CC(=O)O")
        render_image.assert_called_once_with("CC(=O)O")

    @patch("A10.app.find_compound", return_value=None)
    def test_unknown_compound_returns_json_not_found(self, find_compound):
        response = self.client.post("/api/search", json={"smiles": "CC"})

        self.assertEqual(response.status_code, 404)
        self.assertIn("error", response.json)

    def test_invalid_smiles_payload_is_rejected(self):
        response = self.client.post("/api/search", json={"smiles": " "})

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json)

    def test_search_rejects_non_json_request(self):
        response = self.client.post("/api/search", data={"smiles": "CC(=O)O"})

        self.assertEqual(response.status_code, 415)
        self.assertIn("error", response.json)

    def test_malformed_json_receives_json_error(self):
        response = self.client.post(
            "/api/search",
            data="{",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json)

    def test_renderer_runs_both_tools_and_saves_the_png(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            generated_dir = Path(temporary_directory) / "generated"

            def create_output(command, **kwargs):
                if command[0] == "obabel":
                    scene_path = Path(command[command.index("-O") + 1])
                    scene_path.write_text("POV-Ray scene", encoding="utf-8")
                else:
                    image_argument = next(
                        argument for argument in command if argument.startswith("+O")
                    )
                    Path(image_argument[2:]).write_bytes(b"PNG")
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch("A10.app.GENERATED_DIR", generated_dir):
                with patch("A10.app.shutil.which", return_value=None):
                    with patch("A10.app.subprocess.run", side_effect=create_output) as run:
                        image_name = generate_structure_image("CC(=O)O")

            self.assertTrue((generated_dir / image_name).is_file())
            self.assertEqual(
                [call.args[0][0] for call in run.call_args_list],
                ["obabel", "povray"],
            )


if __name__ == "__main__":
    unittest.main()
