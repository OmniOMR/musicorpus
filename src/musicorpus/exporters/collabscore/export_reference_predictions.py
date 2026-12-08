"""Writes the CollabScore OMR system's own predictions, cut into the pages of
the export, for comparing other systems with it.

The repository ships the output of the authors' system in `predicted/`, one
MusicXML file per score, and the CollabScore OMR paper evaluates exactly
those files. They are cut into pages the way the reference transcriptions
are, and written as a Musibench prediction, ready for `musibench evaluate`:

    collabscore-omr-2026-02-19__UFAL.CollabScore__Page__2026-02-19-170000/
    ├── prediction.json             the manifest, `runner` `external`
    └── pages/                      in the shape of the exported dataset
        └── C006_0-p1/
            └── transcription.musicxml  the prediction of the page

The folder may be called anything; the name above is the one Musibench
gives its own predictions, `{model}__{dataset}__{level}__{timestamp}`.

Where the pages are is not taken from `assets/pages.json`, which says where
they are in the reference transcription: the predicted measures are not
those of the reference. The predictions mark their own page and system
breaks, and those are what they are cut at. The pages are those of the
edition: the system read the score one image at a time, and its raw output
in `dmos/` names the image of every page it recognised. That is checked
against the export, image and measure count, page by page, so that every
prediction is put beside the page it was read from.
"""

import json
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

import tqdm
from lmx.musicxml.io.write_musicxml_tree_to_file import write_musicxml_tree_to_file

from ...error_bag import ErrorBag
from ...manifest import MusicorpusManifest
from .export_collabscore import DATASET_FOLDER_NAME, EXPECTED_COMMIT, check_commit
from .input_collabscore_folder import InputCollabScoreFolder, InputScore
from .slice_page_musicxml import PageCut, slice_page_musicxml

MODEL_NAME = "collabscore-omr-2026-02-19"
"""The model, named by the day its predictions were made."""

CREATED_AT = "2026-02-19T17:00:00Z"
"""When the predictions were made: every file of `dmos/` is dated
`2026-02-19-18h`, taken to be the time in France (UTC+1 in February), and
every predicted MusicXML file is encoded on 2026-02-19. Musibench records
when a prediction was made; it is not when the export ran."""

MUSIBENCH_VERSION = "0.1.0"
"""The version of Musibench whose prediction folder structure the manifest
is written for, see its `docs/prediction-folder-structure.md`."""


def export_reference_predictions(input_folder: Path, output_folder: Path):
    """Writes the reference predictions as a Musibench prediction folder."""

    errors = ErrorBag()

    check_commit(input_folder)
    collabscore = InputCollabScoreFolder(folder=input_folder)

    output_folder.mkdir(parents=True)
    _write_prediction_json(output_folder / "prediction.json")

    pages_folder = output_folder / "pages"
    pages_folder.mkdir()

    pages_written = 0
    pages = collabscore.all_pages()
    with tqdm.tqdm(total=len(pages), desc="Exporting predictions") as progress:
        for score in collabscore.scores:
            pages_written += _export_score(score, pages_folder, errors)
            progress.update(len(score.pages))

    print()
    print(f"Predicted pages exported: {pages_written} of {len(pages)}")

    errors.write_report_if_any_errors(file_path=output_folder / "ERRORS.txt")


def _write_prediction_json(file_path: Path) -> None:
    """The manifest of the prediction, for a prediction made outside
    Musibench. The dataset version is that of the dataset this exporter
    makes, and `source` — a field Musibench ignores — says where the
    predictions come from."""
    dataset_manifest = MusicorpusManifest.load_from_file(
        Path(__file__).parent / "assets" / "musicorpus.json"
    )
    prediction = {
        "musibench_version": MUSIBENCH_VERSION,
        "model": {"name": MODEL_NAME, "runner": "external"},
        "dataset": {
            "name": DATASET_FOLDER_NAME,
            "version": dataset_manifest.dataset_version,
        },
        "split": {"splits_file": "splits.json", "name": "test"},
        "subdivision_level": "Page",
        "input_files": ["image.jpg"],
        "output_files": ["transcription.musicxml"],
        "created_at": CREATED_AT,
        "source": {
            "repository": "https://github.com/collabscore/dataset",
            "commit": EXPECTED_COMMIT,
            "folder": "predicted/",
            "description": "The output of the CollabScore OMR system, which the "
            + "CollabScore OMR paper evaluates, cut into the pages of the dataset "
            + "by musicorpus export collabscore --reference-predictions",
        },
    }
    file_path.write_text(json.dumps(prediction, indent=4, ensure_ascii=False) + "\n", "utf-8")


def _export_score(score: InputScore, output_folder: Path, errors: ErrorBag) -> int:
    """Writes the predicted pages of one score, and says how many."""
    try:
        musicxml_root = ET.fromstring(score.predicted_musicxml_path.read_text("utf-8"))
        cuts = locate_predicted_pages(musicxml_root, score)
    except Exception:
        errors.add_error(
            score.ref, "The predicted pages cannot be located:\n" + traceback.format_exc()
        )
        return 0

    written = 0
    for page, cut in zip(score.pages, cuts, strict=True):
        try:
            page_folder = output_folder / page.name
            page_folder.mkdir()
            write_musicxml_tree_to_file(
                file_path=page_folder / "transcription.musicxml",
                musicxml_tree=slice_page_musicxml(musicxml_root, cut),
                pretty=True,
            )
            written += 1
        except Exception:
            errors.add_error(
                page.name, "The predicted page failed to export:\n" + traceback.format_exc()
            )
    return written


def locate_predicted_pages(musicxml_root: ET.Element, score: InputScore) -> list[PageCut]:
    """Where every page of the score is in its predicted MusicXML file, from
    the page and system breaks of the file's first part.

    The predictions state a break only in the first part, and state a new
    page without also stating a new system. Checks that the pages are those
    of the export, by the image each was read from, and that each has the
    systems and measures the system's raw output says it recognised there.
    """
    measures = musicxml_root.findall("part[1]/measure")

    starts_by_page: list[list[int]] = []
    for index, measure in enumerate(measures):
        print_element = measure.find("print")
        new_page = print_element is not None and print_element.get("new-page") == "yes"
        new_system = print_element is not None and print_element.get("new-system") == "yes"
        if index == 0 or new_page:
            starts_by_page.append([index])
        elif new_system:
            starts_by_page[-1].append(index)

    page_starts = [starts[0] for starts in starts_by_page]
    page_ends = page_starts[1:] + [len(measures)]
    cuts = [
        PageCut(measure_start=start, measure_end=end, system_starts=starts)
        for start, end, starts in zip(page_starts, page_ends, starts_by_page, strict=True)
    ]

    dmos_pages = json.loads(score.dmos_json_path.read_text("utf-8"))["pages"]
    # Page urls end in `/f2`, the canvas. A few systems of the raw output
    # have no measures and a region of no width — on the pages `f11` and
    # `f14` of `C449_0`, a score left out — and leave nothing in the MusicXML file, so they
    # are not counted.
    recognised = [
        (
            str(page["page_url"]).rstrip("/").split("/")[-1],
            sum(1 for system in page["systems"] if len(system["measures"]) > 0),
            sum(len(system["measures"]) for system in page["systems"]),
        )
        for page in dmos_pages
    ]
    expected = [page.canvas_id for page in score.pages]
    if [canvas for canvas, _, _ in recognised] != expected:
        raise Exception(
            f"The system recognised the images {[c for c, _, _ in recognised]}, "
            f"and the pages of the export are the images {expected}"
        )

    if len(cuts) != len(score.pages):
        raise Exception(
            f"The predicted MusicXML file has {len(cuts)} pages, "
            f"and the score has {len(score.pages)}"
        )

    found = [
        (page.canvas_id, len(cut.system_starts), cut.measure_end - cut.measure_start)
        for page, cut in zip(score.pages, cuts, strict=True)
    ]
    if found != recognised:
        raise Exception(
            "The breaks of the predicted MusicXML file do not divide it into the "
            "pages the system recognised, as (image, systems, measures):\n"
            f"in the file: {found}\nrecognised: {recognised}"
        )

    return cuts
