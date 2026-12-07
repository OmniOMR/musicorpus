"""Builds a MusiCorpus dataset out of the CollabScore dataset repository.

CollabScore is a page-level dataset: images of whole pages of printed scores
and a reference transcription of each score. So the export produces page
folders with files of their own and no subdivisions:

    C006_0-p1/
    ├── image.jpg               downloaded from the Gallica IIIF server
    └── transcription.musicxml  the page, cut out of the score's MusicXML

The dataset repository keeps changing, and the export is of one commit of it,
`EXPECTED_COMMIT`.
"""

import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from ...error_bag import ErrorBag
from ...manifest import MusicorpusManifest
from ...splits import Splits
from ..download_specification_pdf import download_specification_pdf
from .export_pages import export_pages
from .input_collabscore_folder import InputCollabScoreFolder

DATASET_FOLDER_NAME = "UFAL.CollabScore"

EXPECTED_COMMIT = "f40a3e1d39e8e6d9b1663a6cb6665aa0732b6624"
"""The commit of `collabscore/dataset` the export is made from: the last one
before the CollabScore OMR paper was submitted (10 March 2026), so that the
transcriptions are those the paper evaluated against. Every later commit that
touches the MusicXML transcriptions corrects them.

`assets/pages.json` records which measures each page holds for the
transcriptions of this commit, and no other."""


def export_collabscore(
    input_folder: Path,
    output_folder: Path,
    image_cache: Path | None = None,
    skip_specification_pdf: bool = False,
):
    """Run the dataset export process (converts CollabScore into MusiCorpus)"""

    errors = ErrorBag()
    now = datetime.now()
    assets_folder = Path(__file__).parent / "assets"

    _check_commit(input_folder)
    collabscore = InputCollabScoreFolder(folder=input_folder)

    # === root ===

    output_folder.mkdir(parents=True)

    # musicorpus-specification.pdf
    if not skip_specification_pdf:
        download_specification_pdf(output_folder / "musicorpus-specification.pdf")

    # musicorpus.json
    manifest = MusicorpusManifest.load_from_file(assets_folder / "musicorpus.json")
    manifest.created_at = now
    manifest.write_to_file(output_folder / "musicorpus.json")

    # README.md
    shutil.copy(assets_folder / "README.md", output_folder / "README.md")

    # LICENSE.txt
    # taken from the input rather than kept as an asset of this repository,
    # so that the exported dataset carries the licence CollabScore ships with
    shutil.copy(collabscore.license_path, output_folder / "LICENSE.txt")

    # === pages ===

    summary = export_pages(
        collabscore=collabscore,
        output_folder=output_folder,
        image_cache=image_cache,
        errors=errors,
    )

    # === splits.json ===

    # Every page is a test page. CollabScore is an evaluation benchmark and
    # has no training data; its authors evaluate on all of it. Pages that
    # failed to export are left out, rather than listed and missing — they
    # are in ERRORS.txt.
    exported_page_names = [
        page.name for page in collabscore.all_pages() if (output_folder / page.name).is_dir()
    ]
    Splits(train=[], validation=[], test=exported_page_names).write_to_file(
        output_folder / "splits.json"
    )

    # === finalize ===

    print()
    print(f"Pages exported: {summary.pages} of {len(collabscore.all_pages())}")
    for skipped in summary.skipped_scores:
        print(f"    score not exported: {skipped}")

    errors.write_report_if_any_errors(file_path=output_folder / "ERRORS.txt")


def _check_commit(input_folder: Path) -> None:
    """Refuses a checkout of another commit than the one the export is made
    for: its scores would be cut by page breaks checked for this one."""
    try:
        head = subprocess.run(
            ["git", "-C", str(input_folder), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        print(
            f"WARNING: {input_folder} is not a git repository, so which commit "
            f"it is cannot be checked. The export expects {EXPECTED_COMMIT}."
        )
        return

    if head != EXPECTED_COMMIT:
        raise Exception(
            f"The CollabScore repository is at commit {head}, but the export "
            f"is made from commit {EXPECTED_COMMIT}. Run:\n"
            f"git -C {input_folder} checkout {EXPECTED_COMMIT[:7]}"
        )
