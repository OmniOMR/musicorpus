"""Builds the `metadata.json` of a page.

Only what the sources state is filled in, everything else is `null`: the
title from `dataset.json`; the holding institution, shelfmark, edition date
and composer from the library's record in the score's IIIF manifest; the
printed page number from the manifest's canvas; the page on Gallica; and
that the music is printed common Western notation. Nobody has judged the
clarity, the notation complexity or the kind of systems of the pages, and
the physical size and resolution are not recorded anywhere, so those stay
unknown.

The title is the field that names the score a page belongs to, which a
MusiCorpus dataset has no other way of saying; evaluation can group pages
by it, to compare with results reported per score. So it starts with the
dataset's identifier of the score, e.g. `C006_0 [Dans les coins bleus]`, as
the CollabScore OMR paper lists the scores in its table of results.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from ...page_metadata import PageMetadata
from .input_collabscore_folder import InputPage, InputScore


@dataclass(frozen=True)
class Institution:
    """A holding institution, as `metadata.json` describes it."""

    name: str
    rism_siglum: str | None
    local_siglum: str

    shelfmark_prefix: str
    """What the manifest puts before the shelfmark proper, which names the
    institution and so is left out of `shelfmark`."""


BNF = "Bibliothèque nationale de France"

INSTITUTIONS: dict[str, Institution] = {
    BNF: Institution(
        name=BNF,
        rism_siglum="F-Pn",
        local_siglum="BnF",
        shelfmark_prefix=f"{BNF}, département Musique, ",
    ),
    # The old library of the Paris Conservatoire, in the music department of
    # the BnF since 1942; RISM has replaced its siglum F-Pc with F-Pn. The
    # collection stays in the shelfmark, as the BnF cites it.
    "Ancien fonds du Conservatoire": Institution(
        name=BNF,
        rism_siglum="F-Pn",
        local_siglum="BnF",
        shelfmark_prefix="",
    ),
    # The library of today's Paris Conservatoire, a separate institution;
    # the BnF digitised its copy. No RISM siglum of it could be confirmed.
    "Exemplaire localisé à la Médiathèque Hector Berlioz (CNSMDP)": Institution(
        name="Médiathèque Hector Berlioz, Conservatoire national supérieur "
        + "de musique et de danse de Paris",
        rism_siglum=None,
        local_siglum="CNSMDP",
        shelfmark_prefix="Exemplaire localisé à la Médiathèque Hector Berlioz (CNSMDP), ",
    ),
}
"""The holding institutions, by the `Repository` of the manifests."""

UNCERTAIN_DECADE = re.compile(r"^(?P<decade>\d{3})\.$")
"""The BnF's way of dating to the decade, e.g. `186.` for the 1860s."""


def build_page_metadata(
    dataset_folder_name: str, score: InputScore, page: InputPage
) -> PageMetadata:
    source = score.source

    institution = INSTITUTIONS.get(source.repository)
    if institution is None:
        raise Exception(f"Unknown holding institution: {source.repository!r}")
    if not source.shelfmark.startswith(institution.shelfmark_prefix):
        raise Exception(
            f"The shelfmark {source.shelfmark!r} does not start "
            f"with {institution.shelfmark_prefix!r}"
        )

    return PageMetadata(
        file_name=Path(dataset_folder_name) / page.name / "image.jpg",
        # source document
        institution_name=institution.name,
        institution_rism_siglum=institution.rism_siglum,
        institution_local_siglum=institution.local_siglum,
        shelfmark=source.shelfmark.removeprefix(institution.shelfmark_prefix),
        rism_id_number=None,
        date=_date(source.date),
        page_number=_page_number(page.label),
        page_size=None,
        dpi=None,
        scribal_data=None,
        link=f"{source.gallica_url}/{page.canvas_id}.item",
        # musical work
        title_description=f"{score.ref} {score.title}",
        author=source.composer,
        author_date=source.composer_dates,
        genre_form=None,
        # notation
        notation="CWMN",
        notation_detailed=None,
        production="printed",
        production_detailed=None,
        notation_complexity=None,
        clarity=None,
        systems=None,
    )


def _date(date: str) -> str:
    """`186.` becomes `1860-1869`, any other date is kept as it is."""
    match = UNCERTAIN_DECADE.match(date)
    if match is None:
        return date
    decade = match.group("decade")
    return f"{decade}0-{decade}9"


def _page_number(label: str | None) -> int | str | None:
    if label is None:
        return None
    return int(label) if label.isdigit() else label
