"""Exercise the welcome screen against the same cases as the retrieval evals."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_demo_questions_have_evidence_and_require_ready_global_documents():
    cases = {
        case["question"]: case
        for case in map(
            json.loads, (ROOT / "evals/dataset.jsonl").read_text().splitlines()
        )
        if case["type"] == "answerable"
        and case["expected_passages"]
        and case["expected_answer"]
    }
    filenames = sorted({case["source_document"] for case in cases.values()})
    # Run the shipped JS with only the DOM elements used by enableChat.
    script = (
        """
    const welcome = {
      insertAdjacentHTML(position, html) { this.innerHTML += html; }
    };
    const window = { location: {} };
    const localStorage = { getItem: () => "test" };
    const document = {
      readyState: "loading",
      addEventListener() {},
      getElementById: () => ({
        querySelector: () => welcome, dispatchEvent() {}, focus() {}
      }),
    };
    """
        + (ROOT / "frontend/app.js").read_text()
        + """
    function render(documents) {
      state.documents = documents;
      enableChat();
      const buttons = welcome.innerHTML.matchAll(/class="demo-question">([^<]+)</g);
      return Array.from(buttons, ([, textContent]) => {
        welcome.onclick({target: {closest: () => ({textContent})}});
        return elements.queryInput.value;
      });
    }
    const docs = JSON.parse(process.argv[1]).map(filename => ({
      filename, session_id: "global", status: "ready"
    }));
    console.log(JSON.stringify([
      render(docs),
      docs.map(doc => render([doc])),
      render(docs.map(doc => ({...doc, status: "processing"}))),
      render(docs.map(doc => ({...doc, session_id: "private"}))),
    ]));
    """
    )
    output = subprocess.check_output(
        ["node", "-e", script, json.dumps(filenames)], text=True
    )
    full, singles, processing, private = json.loads(output)
    assert len(set(full)) == len(full) == 5
    assert set(full) <= cases.keys()
    assert not processing and not private
    for filename, single in zip(filenames, singles, strict=True):
        assert single == [q for q in full if cases[q]["source_document"] == filename]
