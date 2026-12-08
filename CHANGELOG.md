# Changelog

All notable changes to this repository are recorded here, in [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) form.

Two things are versioned here and they move independently: the **MusiCorpus specification**, which is the document in [spec/](spec/), and the **`musicorpus` python package**, which is the code. Entries say which one they concern. See [docs/versioning-and-releases.md](docs/versioning-and-releases.md).


## Unreleased

### Added

- **An exporter for the OLiMPiC dataset**: `musicorpus export olimpic --variant scanned|synthetic`, which turns either distributed OLiMPiC archive into a MusiCorpus dataset. Each OLiMPiC sample becomes a grandstaff of a page, and where the notation allows it, the grandstaff is also separated into an upper and a lower staff — the transcription with `lmx`, the image by overlapping two-thirds crops. Grandstaves whose voices cross between the staves are left without staves rather than split by force. Images are written as JPEG at a deliberately low quality, so that the export stays near the size of the archive it was built from; `--jpeg-quality` raises it and `--png` keeps the lossless originals beside the JPEGs. See [docs/exporting-olimpic-dataset.md](docs/exporting-olimpic-dataset.md).

- **An exporter for the CollabScore dataset**: `musicorpus export collabscore`, which turns a clone of the [CollabScore](https://github.com/collabscore/dataset) repository, at the commit whose transcriptions the CollabScore OMR paper evaluated against, into a page-level MusiCorpus dataset of images and MusicXML transcriptions, every page in the test split. Page images are downloaded from the Gallica IIIF server, and each page's MusicXML is cut out of the score's transcription at the page and system breaks of the edition, which the repository does not record at that commit, and which are therefore shipped with the exporter. With `--reference-predictions` instead of `--output`, it exports the CollabScore OMR system's own predictions from the repository instead, cut into the same pages at the system's own page breaks, as a Musibench prediction folder that `musibench evaluate` takes as it is. Every page has a `metadata.json` with the score's identifier and title as `title_description`, e.g. `C006_0 [Dans les coins bleus]`, by which pages can be grouped per score, and with the holding institution, shelfmark, edition date, composer and printed page number of the library's record; what the sources do not state is `null`. See [docs/exporting-collabscore-dataset.md](docs/exporting-collabscore-dataset.md).

### Fixed

- `musicorpus validate` accepts `null` in the `notation`, `production`, `notation_complexity`, `clarity` and `systems` fields of `metadata.json`, as the specification asks for where the value is not specified. It used to report each as an error.

### Changed

- `download_specification_pdf` moved from `exporters/omniomr/` to `exporters/`, so that the URL of the published specification PDF is written down once rather than once per exporter.


## Specification 1.0 — 2026-08-03

The first release of the **MusiCorpus specification** under the tagging scheme in [docs/versioning-and-releases.md](docs/versioning-and-releases.md), tagged `specification-1.0`.

The document is not new. It was published once before, for the dataset publication pre-print, under the unversioned `specification` tag; that tag is the pre-release of 1.0 and stays where it is. Only one addition has landed since, and it is backwards compatible — a dataset conformant to the pre-release is conformant to 1.0.

### Added

- **Image variants.** Alternative renderings of the same sample may be provided as `image.{variant}.jpg` — `image.distorted.jpg`, `image.synthetic.jpg`, `image.binarized.jpg` — beside the default `image.jpg`. Where a variant needs its own subdivision mapping, it goes in `subdivisions.image.{variant}.json`; the default `subdivisions.image.json` keeps describing `image.jpg`.


## 0.1.0 — 2026-08-03

The first release of the `musicorpus` package. The specification is released separately, under its own tags, and is at 1.0.

Before this, the code was a folder of scripts run through a bash wrapper; it could not be installed, imported, or depended upon. It now installs from the repository URL, exposes a python API for reading a dataset, and carries a CLI as a console script.

### Added

- A **python API for reading a dataset**: `Dataset.load(path)`, with `Page`, `Subdivision` and the `Sample` they share. It parses the JSON formats MusiCorpus defines — manifest, splits, layout, page metadata, image subdivisions — and hands back a `Path` for MusicXML, MuNG, kern and images, which belong to other libraries. `musicorpus/__init__.py` is the public surface; see [docs/python-api.md](docs/python-api.md).
- `Layout.load_from_file` and `Layout.parse_from_json`. `layout.json` could be written but not read, so nothing could consume one.
- `musicorpus --version`.
- Two fixture datasets under `tests/data/`, generated and committed: a conformant one the validator reports nothing on, and one that bends the rules on purpose. Both double as worked examples of the layout.
- A CI workflow running ruff, mypy and the tests on python 3.10 and 3.12, plus a job that opens the built wheel to check its data files and entry point.

### Changed

- **The package is installable.** The code moved from `app/` to `src/musicorpus/` with a `pyproject.toml`, replacing the `./musicorpus` bash wrapper and `requirements.txt`. Install it from the repository URL; the CLI becomes a console script. Requires python 3.10 or newer.
- **The base install declares no dependencies.** Reading a dataset is pure standard library. mung, pycocotools, lmx, music21, OpenCV and the rest moved behind the `validation`, `statistics` and `exporters` extras, and running a command without its extra reports which one to install. `opencv-python` became `opencv-python-headless`.
- **Exporters are grouped under one command**: `musicorpus export omniomr` rather than `musicorpus export-omniomr`, so that the commands a dataset consumer needs stay visible at the top level.
- **CLI flags are kebab-case**: `--page-names`, `--extend-splits`, `--n-attempts`, `--book-consistent`, `--ms-documents`, `--ms-editions`, `--ignore-splits-validation`.
- `musicorpus --help` answers in about four hundredths of a second rather than four tenths, because no command imports its dependencies until it runs.
- Module names are snake_case, and `coco_bbox.py` became `coco.py`, which now also holds the COCO metadata classes that used to sit in `mung_to_coco.py`.
- The specification moved to `spec/`, rendered by `spec/build.py`, and `musicorpus export omniomr` now downloads the PDF attached to the `specification-1.0` release rather than the one attached to the pre-release.

### Fixed

- **A manifest written by this package could not be read back on python 3.10.** `created_at` is written with the `Z` designator the specification uses, and `datetime.fromisoformat` only accepted that from python 3.11 onwards, so `musicorpus validate` raised `Invalid isoformat string` on every conformant dataset.
- **CLI error paths exited 0**, reporting failure as success to the shell.
- **The validators caught `KeyboardInterrupt`**, recording a Ctrl-C as a defect in whichever file was being read and carrying on to the next one.
- `CocoBbox` compares and hashes by value, rather than by identity.
- `mung2mxl_staff_index` was a closure over a loop variable.
