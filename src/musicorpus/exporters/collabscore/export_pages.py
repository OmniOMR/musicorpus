"""Writes the folder of every page: image, transcription and metadata."""

import traceback
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import tqdm
from lmx.musicxml.io.write_musicxml_tree_to_file import write_musicxml_tree_to_file

from ...error_bag import ErrorBag
from .build_page_metadata import build_page_metadata
from .download_page_image import download_page_image
from .input_collabscore_folder import SCORES_LEFT_OUT, InputCollabScoreFolder, InputScore
from .slice_page_musicxml import locate_pages, slice_page_musicxml


@dataclass
class ExportSummary:
    """Counts of what the export produced, for the closing report."""

    pages: int = 0
    """Page folders written."""

    skipped_scores: list[str] = field(default_factory=list)
    """Scores that were not exported, and why."""


def export_pages(
    collabscore: InputCollabScoreFolder,
    output_folder: Path,
    image_cache: Path | None,
    errors: ErrorBag,
) -> ExportSummary:
    summary = ExportSummary()
    summary.skipped_scores.extend(
        f"{ref}: there is no reference transcription"
        for ref in collabscore.scores_without_transcription
    )
    summary.skipped_scores.extend(
        f"{ref}: {SCORES_LEFT_OUT[ref]}" for ref in collabscore.scores_left_out
    )

    pages = collabscore.all_pages()
    with tqdm.tqdm(total=len(pages), desc="Exporting pages") as progress:
        for score in collabscore.scores:
            _export_score(score, output_folder, image_cache, errors, summary)
            progress.update(len(score.pages))

    return summary


def _export_score(
    score: InputScore,
    output_folder: Path,
    image_cache: Path | None,
    errors: ErrorBag,
    summary: ExportSummary,
) -> None:
    musicxml_root = ET.fromstring(score.musicxml_path.read_text("utf-8"))
    try:
        cuts = locate_pages(musicxml_root, score)
    except Exception:
        errors.add_error(score.ref, "The pages cannot be located:\n" + traceback.format_exc())
        summary.skipped_scores.append(f"{score.ref}: the pages cannot be located")
        return

    for page, cut in zip(score.pages, cuts, strict=True):
        try:
            metadata = build_page_metadata(output_folder.name, score, page)
            # the image first: a page whose image cannot be had is not
            # exported at all, rather than as a transcription of nothing
            image_bytes = download_page_image(page, image_cache)
            page_folder = output_folder / page.name
            page_folder.mkdir()
            (page_folder / "image.jpg").write_bytes(image_bytes)
            write_musicxml_tree_to_file(
                file_path=page_folder / "transcription.musicxml",
                musicxml_tree=slice_page_musicxml(musicxml_root, cut),
                pretty=True,
            )
            metadata.write_to_file(page_folder / "metadata.json")
            summary.pages += 1
        except Exception:
            errors.add_error(page.name, "The page failed to export:\n" + traceback.format_exc())
