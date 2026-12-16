const form = document.querySelector("#search-form");
const input = document.querySelector("#smiles");
const submitButton = document.querySelector("#submit-button");
const statusMessage = document.querySelector("#status");
const result = document.querySelector("#result");

function addDetail(list, label, value, code = false) {
  const term = document.createElement("dt");
  term.textContent = label;

  const description = document.createElement("dd");
  const content = document.createElement(code ? "code" : "span");
  content.textContent = value || "Not available";
  description.append(content);

  list.append(term, description);
}

function displayResult(data) {
  result.replaceChildren();

  const heading = document.createElement("h2");
  heading.textContent = data.compound.name || "Name not available";

  const details = document.createElement("dl");
  addDetail(details, "ChEMBL ID", data.compound.chembl_id);
  addDetail(details, "Canonical SMILES", data.compound.canonical_smiles, true);
  addDetail(details, "Molecular formula", data.compound.formula);
  addDetail(
    details,
    "Molecular weight",
    data.compound.molecular_weight
      ? `${data.compound.molecular_weight} g/mol`
      : "Not available",
  );
  addDetail(details, "Maximum clinical phase", data.compound.max_phase);
  addDetail(details, "First approval", data.compound.first_approval);

  const image = document.createElement("img");
  image.src = data.image_url;
  image.alt = `3D rendering of ${data.compound.name || "the molecule"}`;

  const imageCaption = document.createElement("p");
  imageCaption.className = "caption";
  imageCaption.textContent = "3D molecule rendering generated with Open Babel and POV-Ray.";

  result.append(heading, details, image, imageCaption);
  result.hidden = false;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  result.replaceChildren();
  result.hidden = true;
  statusMessage.textContent = "Searching ChEMBL and rendering the molecule…";
  statusMessage.className = "status";
  submitButton.disabled = true;

  try {
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ smiles: input.value }),
    });
    const data = await response.json();

    if (!response.ok) {
      throw new Error(data.error || "The search failed. Please try again.");
    }

    displayResult(data);
    statusMessage.textContent = "Compound found.";
  } catch (error) {
    statusMessage.textContent =
      error instanceof Error ? error.message : "The search failed. Please try again.";
    statusMessage.className = "status error";
  } finally {
    submitButton.disabled = false;
  }
});
