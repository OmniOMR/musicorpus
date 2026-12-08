"""Reads the CollabScore dataset as it is distributed, before any conversion.

The dataset is a git repository, https://github.com/collabscore/dataset, and
only these parts of it are read:

    dataset/
    ├── LICENSE.md
    ├── dataset.json                the list of scores, with their titles
    ├── ground_truth/
    │   └── C006_0.musicxml         the reference transcription of a score
    ├── iiif/
    │   └── C006_0_mnf.json         IIIF manifest: the images of the score's
    │                               printed document, title pages included,
    │                               and the library's record of the document
    ├── predicted/
    │   └── C006_0.musicxml         the CollabScore OMR system's own
    │                               transcription of the score
    └── dmos/
        └── C006_0.json             the same system's raw output, page by page

A score is one piece, spread over several pages. The page images are not in
the repository: they are downloaded from the IIIF image server of Gallica.

`predicted/` and `dmos/` are read only to export the reference predictions,
see `export_reference_predictions.py`.

What the repository does not say, at the commit the export is made from, is
which images are pages of music, and which measures of the transcription
each of them holds. That is in `assets/pages.json`, see `PAGES_PATH`.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

PAGES_PATH = Path(__file__).parent / "assets" / "pages.json"
"""The pages of music of every score: the canvas of the score's IIIF manifest
each page is, and the measures that start its systems, by their `number` in
the MusicXML file. A page starts with its first system.

The dataset's own record of this is the IIIF annotations of `iiif/*_annot.json`,
added by commit `ef30b95`, three months after the one the export is made from;
the transcriptions did not change in between. The annotations and the page and
system breaks of the MusicXML files disagree in places — the files the
authors corrected in February 2026 were re-saved from MuseScore, which wrote
its own layout (the others are Finale and Sibelius exports of 2023), and the
annotations name some measures wrong — so neither was taken as it is. A break was taken where both
put it; where they disagree, the bars of the page were counted in the image,
and for `C307_0`, which MuseScore laid out anew, the annotations were
compared with the layout the authors later corrected by hand.
"""

SCORES_LEFT_OUT: dict[str, str] = {
    "C437_0": "the transcription lacks the piano accompaniment (added later, 9a4c804)",
    "C438_0": "the transcription lacks the piano accompaniment (added later, f9aa3ed)",
    "C449_0": "the tenors have an octave clef the edition does not print (fixed later, 1417aa6)",
}
"""Scores that have a transcription, and are not exported, and why.

At this commit, the transcriptions of both choruses have the four voices and
not the piano the edition accompanies them with — on every page. The OMR
paper evaluated against them as they are (its element counts are those of the
voices alone), but a page-level transcription missing a third of what the
image shows would penalise a model for transcribing what is printed. Leaving
them out is the fairer way to be comparable with the paper.

`C449_0` has the two tenor parts under a treble clef an octave down, which
the edition prints without the 8, and every one of their notes an octave below
what the image shows. A model that reads the page as printed is charged twice
for half the notes, about 80 % against the 14 % the paper reports. The
authors fixed it later.
"""


@dataclass(frozen=True)
class InputPage:
    """One page of music of a score."""

    score_ref: str
    """The score this page belongs to, e.g. `C006_0`."""

    number: int
    """1-based number of the page among the pages of music of the score.

    The first page of music is not the first page of the source document,
    which usually starts with a title page — `p1` of `C006_0` is the canvas
    `f2`. The numbering is the dataset's own.
    """

    canvas_id: str
    """The canvas of the Gallica document the page is, e.g. `f2`."""

    canvas_width: int
    canvas_height: int
    """Size of the canvas: the full resolution of the digitisation."""

    image_url: str
    """The IIIF URL of the whole page image."""

    system_starts: list[str]
    """The `number` of the first measure of each system of the page, in the
    MusicXML file of the score."""

    label: str | None
    """The label of the canvas in the manifest: the page number printed in
    the edition, e.g. `2`, which is not `number`. `None` if there is none."""

    @property
    def name(self) -> str:
        """The MusiCorpus page folder name, e.g. `C006_0-p1`."""
        return f"{self.score_ref}-p{self.number}"


@dataclass(frozen=True)
class SourceDocument:
    """The printed document a score is read from, as the library's record in
    its IIIF manifest describes it. The values are the manifest's own, in
    French."""

    repository: str
    """Who holds the copy that was digitised, e.g. `Bibliothèque nationale
    de France` or `Ancien fonds du Conservatoire`."""

    shelfmark: str
    """The shelfmark, prefixed with where it applies, e.g. `Bibliothèque
    nationale de France, département Musique, FOL-VM7-12663`."""

    date: str
    """The year of the edition, e.g. `1884`, or `186.` for the 1860s."""

    composer: str
    """e.g. `Saint-Saëns, Camille`. Not always Saint-Saëns: `C010_0` is
    *God save the King*, by Henry Carey."""

    composer_dates: str
    """e.g. `1835-1921`."""

    gallica_url: str
    """The document on Gallica, e.g.
    `https://gallica.bnf.fr/ark:/12148/bpt6k11620473`."""


COMPOSER_PATTERN = re.compile(r"^(?P<name>.+) \((?P<dates>[^()]+)\)\.(?P<roles>.*)$")
"""A creator of the manifest, e.g. `Saint-Saëns, Camille (1835-1921).
Compositeur`, with the roles after the dates, separated by full stops."""


@dataclass(frozen=True)
class InputScore:
    """One score of the dataset that has a reference transcription."""

    ref: str
    """The dataset's identifier of the score, e.g. `C006_0`."""

    title: str
    """The title as `dataset.json` gives it, e.g. `[Dans les coins bleus]`."""

    musicxml_path: Path
    """The reference transcription of the whole score."""

    predicted_musicxml_path: Path
    """The CollabScore OMR system's transcription of the whole score, the
    one its paper evaluates. It has the page breaks of the edition."""

    dmos_json_path: Path
    """The CollabScore OMR system's raw output: for each page it recognised,
    the image it read and the systems and measures it found there."""

    source: SourceDocument
    """The printed document the score is read from."""

    pages: list[InputPage] = field(default_factory=list)
    """The pages of music, in order."""


class InputCollabScoreFolder:
    """The cloned `collabscore/dataset` repository, parsed."""

    def __init__(self, folder: Path):
        self.folder = folder

        dataset_json = json.loads((folder / "dataset.json").read_text("utf-8"))
        pages_json = json.loads(PAGES_PATH.read_text("utf-8"))

        self.scores: list[InputScore] = []
        """Scores that have a reference transcription, in `dataset.json` order."""

        self.scores_without_transcription: list[str] = []
        """Scores listed in `dataset.json` with no file in `ground_truth/`.

        `C446_0` and `R042_0`: their reference transcriptions are not in the
        repository, and the OMR evaluation paper leaves them out.
        """

        self.scores_left_out: list[str] = []
        """Scores of `SCORES_LEFT_OUT` the dataset lists."""

        for opus in dataset_json["list_opus"]:
            ref = str(opus["ref"])
            if ref in SCORES_LEFT_OUT:
                self.scores_left_out.append(ref)
                continue
            musicxml_path = folder / "ground_truth" / f"{ref}.musicxml"
            if not musicxml_path.exists():
                self.scores_without_transcription.append(ref)
                continue
            score_pages = pages_json[ref]
            manifest = json.loads((folder / "iiif" / f"{ref}_mnf.json").read_text("utf-8"))
            self.scores.append(
                InputScore(
                    ref=ref,
                    title=str(opus["title"]).strip(),
                    musicxml_path=musicxml_path,
                    predicted_musicxml_path=folder / "predicted" / f"{ref}.musicxml",
                    dmos_json_path=folder / "dmos" / f"{ref}.json",
                    source=_load_source(ref, manifest),
                    pages=_load_pages(ref, manifest, score_pages["pages"]),
                )
            )

        if len(self.scores) == 0:
            raise Exception(f"No scores with a reference transcription found in: {folder}")

    @property
    def license_path(self) -> Path:
        """The repository's licence, copied into the export as `LICENSE.txt`."""
        return self.folder / "LICENSE.md"

    def all_pages(self) -> list[InputPage]:
        return [page for score in self.scores for page in score.pages]


def _load_pages(ref: str, manifest: dict, pages: list[dict]) -> list[InputPage]:
    canvases: dict[str, dict] = {}
    for canvas in manifest["items"]:
        # canvas ids end in `/f2/canvas`
        canvas_id = str(canvas["id"]).rstrip("/").split("/")[-2]
        canvases[canvas_id] = canvas

    input_pages: list[InputPage] = []
    for number, page in enumerate(pages, start=1):
        canvas = canvases[str(page["canvas"])]
        image = canvas["items"][0]["items"][0]["body"]
        image_service = str(image["service"][0]["id"])
        input_pages.append(
            InputPage(
                score_ref=ref,
                number=number,
                canvas_id=str(page["canvas"]),
                canvas_width=int(canvas["width"]),
                canvas_height=int(canvas["height"]),
                image_url=f"{image_service}/full/max/0/default.jpg",
                system_starts=[str(n) for n in page["systems"]],
                label=_first_value(canvas.get("label")),
            )
        )
    return input_pages


def _load_source(ref: str, manifest: dict) -> SourceDocument:
    """The library's record of the document, from the manifest's `metadata`,
    whose entries are labelled in English and valued in French."""
    record: dict[str, list[str]] = {}
    for entry in manifest["metadata"]:
        label = _first_value(entry["label"], prefer="en")
        record[str(label)] = [str(v) for values in entry["value"].values() for v in values]

    def single(label: str) -> str:
        values = record.get(label, [])
        if len(values) != 1:
            raise Exception(f"{ref}: the manifest has {len(values)} values of {label!r}")
        return values[0]

    composers = []
    for creator in record.get("Creator", []):
        match = COMPOSER_PATTERN.match(creator)
        if match is not None and "Compositeur" in match.group("roles"):
            composers.append(match)
    if len(composers) != 1:
        raise Exception(f"{ref}: the manifest names {len(composers)} composers")

    return SourceDocument(
        repository=single("Repository"),
        shelfmark=single("Shelfmark"),
        date=single("Date"),
        composer=composers[0].group("name"),
        composer_dates=composers[0].group("dates"),
        gallica_url=single("Images source"),
    )


def _first_value(language_map: dict | None, prefer: str | None = None) -> str | None:
    """The first value of a IIIF language map, e.g. `{"none": ["2"]}`, in
    the `prefer`red language where there is one."""
    if not language_map:
        return None
    values = language_map.get(prefer) or next(iter(language_map.values()))
    return str(values[0]) if values else None
