# Exporting CollabScore Dataset to MusiCorpus

[CollabScore](https://github.com/collabscore/dataset) is an OMR evaluation benchmark of whole printed pages: scores by Camille Saint-Saëns, each with a reference transcription. It is described in [Rigaux et al., DLfM 2026](https://hal.science/hal-05515751), and the CollabScore OMR system is evaluated against it in [Lemaitre et al., 2026](https://hal.science/hal-05545419). The export turns it into one MusiCorpus dataset, `UFAL.CollabScore`: 166 pages of 21 scores, each with its image and its MusicXML transcription, all in the test split.

The export needs a clone of the dataset repository, the `exporters` extra of the `musicorpus` package, and a network connection: the page images are not in the repository, they are downloaded from the Gallica IIIF server of the National Library of France.


## 1. Clone the dataset

```bash
git clone https://github.com/collabscore/dataset collabscore-dataset
git -C collabscore-dataset checkout f40a3e1
```

The repository is still being corrected and has no releases, so the export is made from one commit of it, and refuses a checkout of another. `f40a3e1` is the last commit before the CollabScore OMR paper was submitted, so its transcriptions are the ones the paper evaluated against, and results on the export are comparable with the paper's.


## 2. Run the export

```bash
musicorpus export collabscore \
  --collabscore collabscore-dataset \
  --output UFAL.CollabScore \
  --image-cache collabscore-images
```

The output folder must be called `UFAL.CollabScore`. Add `--force` to overwrite it if it exists.

`--image-cache` is optional. Without it, every run downloads all 166 page images, about 100 MB, which takes several minutes, since the server takes up to ten seconds per image; with it, the images are kept in that folder and the next run takes them from there.

`--skip-specification-pdf` skips downloading the MusiCorpus specification PDF into the dataset root. `musicorpus validate` expects to find it there.

When the export finishes, it prints how many pages it exported and which scores it left out, and why. An `ERRORS.txt` in the output folder means that something went wrong; a clean export writes none.


## 3. Validate the result

```bash
musicorpus validate \
  --dataset UFAL.CollabScore \
  --output collabscore-errors.txt
```

A clean export validates with no errors.


## What the export produces

```
UFAL.CollabScore/ 📚
├── musicorpus.json 🏛️
├── musicorpus-specification.pdf
├── README.md
├── LICENSE.txt
├── splits.json 🪓
│
└── C006_0-p1/ 📜
    ├── image.jpg 🖼️
    └── transcription.musicxml 📄
```

**Page names** are `{score}-p{page}`, out of the dataset's score identifier and the number of the page among the score's pages of music. `p1` is usually the second image of the Gallica document, after the title page.

**`splits.json`** puts every page into `test`, which is how the CollabScore authors use the dataset.

**`image.jpg`** is the full image the Gallica IIIF image service serves for the page, `.../full/max/0/default.jpg`, written as it arrives. The server serves half the resolution of the digitisation, about 2300 by 3100 pixels.

**`transcription.musicxml`** is the page cut out of the score's MusicXML transcription, with the attributes in force at the start of the page restated on its first measure, and with the system breaks of the edition. The notes are as the dataset has them.

There is no `layout.json`. The dataset's later commits annotate the regions of systems and measures, but with errors that leave nearly a third of the pages without a usable layout.

The dataset's MEI files are not exported. They are Verovio conversions of the MusicXML, which is what the authors evaluate against.

Four of the 25 scores the dataset lists are left out:

- `C446_0` and `R042_0` have no transcription at this commit, and the paper leaves them out too.
- `C437_0` and `C438_0` are choruses with piano, transcribed at this commit without the piano, which the authors added later. The paper evaluated against them as they are, but a page-level model that transcribes the printed piano would be penalised for it, so they are left out — the export is comparable with the paper on 21 of its 23 scores. They are listed in `SCORES_LEFT_OUT` in `exporters/collabscore/input_collabscore_folder.py`.


### Where the pages are

The repository does not say, at this commit, which images are pages of music, nor which measures each of them holds. The MusicXML files have page and system breaks, but not all of them are the edition's. The files were exported from Finale and Sibelius in 2023, and the ten the authors corrected in February 2026 were re-saved from MuseScore, which wrote its own layout: where a system of the edition did not fit on its page, it wrapped the last measure onto a system or a page of its own. `C452_0` has 28 pages in its file and 15 in print.

So the division into pages is recorded with the exporter, in `exporters/collabscore/assets/pages.json`: for each page, its image in the score's IIIF manifest, and the numbers of the measures that start its systems. It was settled from the MusicXML breaks and the IIIF annotations of the dataset's commit `ef30b95`, whose transcriptions are those of `f40a3e1` and which annotates the images with their measures. A break was taken where both put it. Where they disagree, the bars were counted in the images. For `C307_0`, which MuseScore laid out anew altogether, the annotations were compared with the layout the authors later corrected by hand.
