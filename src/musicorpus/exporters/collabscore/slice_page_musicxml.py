"""Cuts the MusicXML file of a whole score into the MusicXML file of one page."""

import copy
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from lmx.musicxml.attributes.get_head_attributes import get_head_attributes
from lmx.musicxml.attributes.sort_attributes import sort_attributes

from .input_collabscore_folder import InputScore

HEAD_ELEMENTS = ("work", "movement-number", "movement-title", "identification", "defaults")
"""Elements before `part-list` that are carried into every page, in the
order MusicXML requires.

`<credit>` is not among them. Credits are text the score editor placed on
its own pages — titles, running page numbers — and its pages are not always
the edition's, so a credit may well name the wrong page.
"""

SINGLE_ATTRIBUTES = ("divisions", "time", "staves", "part-symbol", "transpose")
"""`<attributes>` children that hold for the whole part, the latest wins."""

PER_STAFF_ATTRIBUTES = ("key", "clef", "staff-details")
"""`<attributes>` children that may differ per staff, by their `number`."""

CLEF_ATTRIBUTES_TO_DROP = ("additional", "after-barline", "size")
"""Clef attributes describing a courtesy or mid-measure clef, which the clef
re-stated at the top of a page is not."""


@dataclass(frozen=True)
class PageCut:
    """Where one page is in the MusicXML file of its score."""

    measure_start: int
    measure_end: int
    """The page is the measures `[measure_start, measure_end)` of every part,
    by their index in the part."""

    system_starts: list[int]
    """Index of the first measure of each system, the first being
    `measure_start`."""


def locate_pages(musicxml_root: ET.Element, score: InputScore) -> list[PageCut]:
    """Where every page of the score is, from the system starts its pages
    list, and checks that the pages take up the whole score, in order."""
    numbers = [str(m.get("number")) for m in musicxml_root.findall("part[1]/measure")]
    if len(set(numbers)) != len(numbers):
        raise Exception("The measure numbers of the score repeat")
    index_of = {number: index for index, number in enumerate(numbers)}

    starts_by_page = [[index_of[n] for n in page.system_starts] for page in score.pages]
    page_starts = [starts[0] for starts in starts_by_page]
    page_ends = page_starts[1:] + [len(numbers)]

    all_starts = [start for starts in starts_by_page for start in starts]
    if all_starts[0] != 0 or all_starts != sorted(set(all_starts)):
        raise Exception(f"The systems of the score do not follow each other: {all_starts}")

    return [
        PageCut(measure_start=start, measure_end=end, system_starts=starts)
        for start, end, starts in zip(page_starts, page_ends, starts_by_page, strict=True)
    ]


def slice_page_musicxml(musicxml_root: ET.Element, cut: PageCut) -> ET.ElementTree:
    """Builds the single-page MusicXML document of the page `cut` locates.

    Each part keeps only the measures of the page. The first measure of each
    part is given the attributes in force there — divisions, key, time,
    clefs, transposition — that were set on earlier pages, because a page
    file has to stand on its own. The time signature is marked
    `print-object="no"`: the edition does not repeat it on a new page, and
    MusiCorpus asks for invisible signatures to be encoded as such. Clefs and
    keys are printed at the start of every system, so they stay visible.

    The system breaks are rewritten to those of `cut`, and the page
    breaks removed: the document is one page.
    """
    root = ET.Element("score-partwise", {"version": musicxml_root.get("version", "4.0")})
    for tag in HEAD_ELEMENTS:
        for element in musicxml_root.findall(tag):
            root.append(copy.deepcopy(element))
    _declare_explicit_breaks(root)

    part_list = musicxml_root.find("part-list")
    assert part_list is not None, "The MusicXML file has no <part-list>"
    root.append(copy.deepcopy(part_list))

    system_starts = set(cut.system_starts[1:])

    for part in musicxml_root.findall("part"):
        measures = part.findall("measure")
        context = _attributes_in_force(measures[: cut.measure_start])

        page_part = ET.SubElement(root, "part", dict(part.attrib))
        for index in range(cut.measure_start, cut.measure_end):
            measure = copy.deepcopy(measures[index])
            _set_breaks(measure, new_system=index in system_starts)
            if index == cut.measure_start:
                _restate_attributes(measure, context)
            page_part.append(measure)

    return ET.ElementTree(root)


def _declare_explicit_breaks(root: ET.Element) -> None:
    """States in `identification/encoding` that the page and system breaks
    are encoded explicitly, replacing whatever the source file stated.

    Three source files (`C009_0`, `C013_0`, `C024_0`) declare that they are
    not, though they encode every break. Either way, the page file holds the
    system breaks of its `PageCut` — the edition's from `assets/pages.json`
    for a reference transcription, the system's own for a prediction — so the
    declaration is true of it.
    """
    identification = root.find("identification")
    if identification is None:
        identification = ET.Element("identification")
        # after work and movement titles, before defaults
        position = len([c for c in root if c.tag in ("work", "movement-number", "movement-title")])
        root.insert(position, identification)

    encoding = identification.find("encoding")
    if encoding is None:
        encoding = ET.SubElement(identification, "encoding")

    for supports in encoding.findall('supports[@element="print"]'):
        if supports.get("attribute") in ("new-system", "new-page"):
            encoding.remove(supports)
    for attribute in ("new-page", "new-system"):
        ET.SubElement(
            encoding,
            "supports",
            {"element": "print", "attribute": attribute, "type": "yes", "value": "yes"},
        )


def _attributes_in_force(measures: list[ET.Element]) -> dict[str, ET.Element]:
    """The latest of each attribute set in the measures, by kind (and staff).

    Keys are `time` for a part-wide attribute and `clef/2` for a per-staff
    one. A key signature without a `number` applies to every staff and
    replaces the per-staff ones, and the other way around.
    """
    context: dict[str, ET.Element] = {}
    for measure in measures:
        for attributes in measure.iterfind("attributes"):
            for child in attributes:
                if child.tag in SINGLE_ATTRIBUTES:
                    context[child.tag] = child
                elif child.tag in PER_STAFF_ATTRIBUTES:
                    number = child.get("number")
                    if number is None:
                        for key in [k for k in context if k.startswith(child.tag + "/")]:
                            del context[key]
                        context[child.tag + "/all"] = child
                    else:
                        context.pop(child.tag + "/all", None)
                        context[f"{child.tag}/{number}"] = child
    return context


def _restate_attributes(measure: ET.Element, context: dict[str, ET.Element]) -> None:
    """Adds to the head `<attributes>` of `measure` whatever `context` holds
    that the measure does not state itself."""
    if len(context) == 0:
        return
    head = get_head_attributes(measure, create_if_missing=True)
    assert head is not None

    for key, element in context.items():
        tag, _, number = key.partition("/")
        if any(_same_slot(child, tag, number) for child in head):
            continue  # the measure sets it itself, e.g. a key change on the page's first measure

        restated = copy.deepcopy(element)
        if tag == "time":
            restated.set("print-object", "no")
        if tag == "clef":
            for attribute in CLEF_ATTRIBUTES_TO_DROP:
                restated.attrib.pop(attribute, None)
        head.append(restated)

    sort_attributes(head)


def _same_slot(child: ET.Element, tag: str, number: str) -> bool:
    if child.tag != tag:
        return False
    if number in ("", "all"):
        return True
    return child.get("number") in (None, number)


def _set_breaks(measure: ET.Element, new_system: bool) -> None:
    """Makes the measure start a new system or not; never a new page."""
    print_element = measure.find("print")
    if print_element is None:
        if not new_system:
            return
        print_element = ET.Element("print")
        measure.insert(0, print_element)

    print_element.attrib.pop("new-page", None)
    print_element.attrib.pop("page-number", None)
    if new_system:
        print_element.set("new-system", "yes")
    else:
        print_element.attrib.pop("new-system", None)

    if len(print_element) == 0 and len(print_element.attrib) == 0:
        measure.remove(print_element)
