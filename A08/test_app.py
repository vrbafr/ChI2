import unittest
from unittest.mock import patch

from app import app


class CompoundSearchTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    @patch("app.find_compound")
    def test_search_displays_first_compound_details(self, find_compound):
        find_compound.return_value = {
            "molecule_chembl_id": "CHEMBL539",
            "pref_name": "ACETIC ACID",
            "molecule_structures": {"canonical_smiles": "CC(=O)O"},
            "molecule_properties": {
                "full_molformula": "C2H4O2",
                "full_mwt": "60.05",
            },
            "max_phase": "4.0",
            "first_approval": 1982,
        }

        response = self.client.post("/", data={"smiles": "CC(=O)O"})

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"CHEMBL539", response.data)
        self.assertIn(b"ACETIC ACID", response.data)
        self.assertIn(b"C2H4O2", response.data)
        find_compound.assert_called_once_with("CC(=O)O")

    @patch("app.find_compound")
    def test_search_reports_no_match(self, find_compound):
        find_compound.return_value = None

        response = self.client.post("/", data={"smiles": "not-a-match"})

        self.assertIn(b"No exact canonical SMILES match", response.data)

    @patch("app.find_compound")
    def test_blank_search_does_not_query_chembl(self, find_compound):
        response = self.client.post("/", data={"smiles": "  "})

        self.assertIn(b"Enter a SMILES structure", response.data)
        find_compound.assert_not_called()


if __name__ == "__main__":
    unittest.main()
