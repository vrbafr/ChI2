import struct
import threading
import zlib

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

import A10.app as chemistry


SMILES = "CC(=O)O"
COMPOUND = {
    "molecule_chembl_id": "CHEMBL539",
    "pref_name": "ACETIC ACID",
    "molecule_structures": {"canonical_smiles": SMILES},
    "molecule_properties": {"full_molformula": "C2H4O2", "full_mwt": "60.05"},
    "max_phase": "4.0",
    "first_approval": 1982,
}


def _png_pixel():
    def chunk(name, data):
        return (
            struct.pack(">I", len(data))
            + name
            + data
            + struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    pixel = zlib.compress(b"\x00\x00\x80\xff\xff")
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", pixel)
        + chunk(b"IEND", b"")
    )


@pytest.fixture
def web_server(monkeypatch, tmp_path):
    state = {"smiles": [], "rendered": []}
    static_dir = tmp_path / "static"
    generated_dir = static_dir / "generated"
    static_dir.mkdir()
    for asset_name in ("app.js", "style.css"):
        asset = chemistry.APP_DIR / "static" / asset_name
        (static_dir / asset_name).write_bytes(asset.read_bytes())
    monkeypatch.setattr(chemistry.app, "static_folder", static_dir)
    monkeypatch.setattr(chemistry, "GENERATED_DIR", generated_dir)

    def find_compound(smiles):
        state["smiles"].append(smiles)
        return COMPOUND

    def generate_structure_image(smiles):
        state["rendered"].append(smiles)
        generated_dir.mkdir(parents=True, exist_ok=True)
        (generated_dir / "test-molecule.png").write_bytes(_png_pixel())
        return "test-molecule.png"

    monkeypatch.setattr(chemistry, "find_compound", find_compound)
    monkeypatch.setattr(chemistry, "generate_structure_image", generate_structure_image)

    chemistry.app.config["TESTING"] = True
    server = make_server("127.0.0.1", 0, chemistry.app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        yield f"http://127.0.0.1:{server.server_port}", state
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


def test_search_form_shows_chembl_data_and_rendered_molecule(browser, web_server):
    base_url, state = web_server
    page = browser.new_page()
    try:
        page.goto(base_url)
        page.get_by_label("SMILES structure").fill(SMILES)

        with page.expect_response(
            lambda response: response.url.endswith("/api/search")
        ) as api_response:
            with page.expect_response(
                lambda response: response.url.endswith(
                    "/static/generated/test-molecule.png"
                )
            ) as image_response:
                page.get_by_role("button", name="Search").click()

        response = api_response.value
        assert response.status == 200
        assert response.request.post_data_json == {"smiles": SMILES}
        assert response.json()["compound"]["chembl_id"] == "CHEMBL539"

        expect(page.get_by_role("heading", name="ACETIC ACID")).to_be_visible()
        expect(page.locator("#result")).to_contain_text("CHEMBL539")
        expect(page.locator("#result")).to_contain_text("C2H4O2")
        expect(page.locator("#result")).to_contain_text("60.05 g/mol")
        expect(page.locator("#status")).to_have_text("Compound found.")

        image_response = image_response.value
        assert image_response.status == 200
        assert image_response.headers["content-type"].startswith("image/png")
        assert image_response.body().startswith(b"\x89PNG\r\n\x1a\n")

        image = page.get_by_role("img", name="3D rendering of ACETIC ACID")
        expect(image).to_be_visible()
        page.wait_for_function(
            "() => {"
            " const image = document.querySelector('#result img');"
            " return Boolean(image && image.complete && image.naturalWidth > 0);"
            "}"
        )
        assert state["smiles"] == [SMILES]
        assert state["rendered"] == [SMILES]
    finally:
        page.close()


def test_unknown_compound_is_reported_without_rendering(browser, web_server, monkeypatch):
    base_url, state = web_server
    monkeypatch.setattr(chemistry, "find_compound", lambda _smiles: None)
    page = browser.new_page()
    try:
        page.goto(base_url)
        page.get_by_label("SMILES structure").fill(SMILES)

        with page.expect_response(
            lambda response: response.url.endswith("/api/search")
        ) as api_response:
            page.get_by_role("button", name="Search").click()

        assert api_response.value.status == 404
        expect(page.locator("#status")).to_have_text(
            "No exact canonical SMILES match was found in ChEMBL."
        )
        expect(page.locator("#result")).to_be_hidden()
        assert state["rendered"] == []
    finally:
        page.close()
