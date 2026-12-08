# Exporting CollabScore Dataset to MusiCorpus

[CollabScore](https://github.com/collabscore/dataset) is an OMR evaluation benchmark of whole printed pages: scores by Camille Saint-Saëns, each with a reference transcription. It is described in [Rigaux et al., DLfM 2026](https://hal.science/hal-05515751), and the CollabScore OMR system is evaluated against it in [Lemaitre et al., 2026](https://hal.science/hal-05545419). The export turns it into one MusiCorpus dataset, `UFAL.CollabScore`: 152 pages of 20 scores, each with its image and its MusicXML transcription, all in the test split.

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

`--image-cache` is optional. Without it, every run downloads all 152 page images, about 90 MB, which takes several minutes, since the server takes up to ten seconds per image; with it, the images are kept in that folder and the next run takes them from there.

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
    ├── transcription.musicxml 📄
    └── metadata.json 🏛️
```

**Page names** are `{score}-p{page}`, out of the dataset's score identifier and the number of the page among the score's pages of music. `p1` is usually the second image of the Gallica document, after the title page.

**`splits.json`** puts every page into `test`, which is how the CollabScore authors use the dataset.

**`image.jpg`** is the full image the Gallica IIIF image service serves for the page, `.../full/max/0/default.jpg`, written as it arrives. The server serves half the resolution of the digitisation, about 2300 by 3100 pixels.

**`transcription.musicxml`** is the page cut out of the score's MusicXML transcription, with the attributes in force at the start of the page restated on its first measure, and with the system breaks of the edition. The notes are as the dataset has them.

**`metadata.json`** fills in what the sources state, and leaves the rest `null`. `title_description` is the dataset's identifier of the score followed by its title as the dataset lists it, e.g. `C006_0 [Dans les coins bleus]`, which is how the CollabScore OMR paper names the scores in its table of results. It is what tells which score a page is of, and pages can be grouped by it to compare with results reported per score. The holding institution, shelfmark, date of the edition and composer are the library's, from the record in the score's IIIF manifest: 14 scores are held by the Bibliothèque nationale de France (RISM `F-Pn`), 3 of them in the *Ancien fonds du Conservatoire*, which stays in the shelfmark, and 6 by the Médiathèque Hector Berlioz of the Paris Conservatoire (`CNSMDP`, with no RISM siglum given); the BnF digitised all of them. The composer is Saint-Saëns but for `C010_0`, *God save the King*, by Henry Carey. `page_number` is the page number printed in the edition, `link` the page on Gallica, and the notation is printed CWMN. Nobody has judged the clarity, the notation complexity or the kind of systems of the pages, and their physical size and resolution are not recorded, so those fields are `null`.

There is no `layout.json`. The dataset's later commits annotate the regions of systems and measures, but with errors that leave nearly a third of the pages without a usable layout.

The dataset's MEI files are not exported. They are Verovio conversions of the MusicXML, which is what the authors evaluate against.

Five of the 25 scores the dataset lists are left out:

- `C446_0` and `R042_0` have no transcription at this commit, and the paper leaves them out too.
- `C437_0` and `C438_0` are choruses with piano, transcribed at this commit without the piano, which the authors added later. The paper evaluated against them as they are, but a page-level model that transcribes the printed piano would be penalised for it, so they are left out.
- `C449_0` has its two tenor parts transcribed under a treble clef an octave down, which the edition prints as a plain treble clef, so all their notes are an octave lower than the image shows. A model that reads them as printed is charged twice for every one — the authors' own predictions score about 80 % on it against the 14 % the paper reports — so it is left out too. The authors corrected it later, in `1417aa6`.

The export is comparable with the paper on 20 of its 23 scores. The scores left out are listed in `SCORES_LEFT_OUT` in `exporters/collabscore/input_collabscore_folder.py`.


### Where the pages are

The repository does not say, at this commit, which images are pages of music, nor which measures each of them holds. The MusicXML files have page and system breaks, but not all of them are the edition's. The files were exported from Finale and Sibelius in 2023, and the ten the authors corrected in February 2026 were re-saved from MuseScore, which wrote its own layout: where a system of the edition did not fit on its page, it wrapped the last measure onto a system or a page of its own. `C452_0` has 28 pages in its file and 15 in print.

So the division into pages is recorded with the exporter, in `exporters/collabscore/assets/pages.json`: for each page, its image in the score's IIIF manifest, and the numbers of the measures that start its systems. It was settled from the MusicXML breaks and the IIIF annotations of the dataset's commit `ef30b95`, whose transcriptions are those of `f40a3e1` and which annotates the images with their measures. A break was taken where both put it. Where they disagree, the bars were counted in the images. For `C307_0`, which MuseScore laid out anew altogether, the annotations were compared with the layout the authors later corrected by hand.


## The CollabScore OMR system's predictions

The repository also holds the output of the authors' own OMR system, in `predicted/`: one MusicXML file per score, the files the OMR paper evaluates in its *Our OMR* columns. The same command exports them, cut into the pages of the dataset, as a [Musibench](https://github.com/OmniOMR/musibench) prediction, so that other systems can be compared with it on the same pages:

```bash
musicorpus export collabscore \
  --collabscore collabscore-dataset \
  --reference-predictions musibench/predictions/collabscore-omr-2026-02-19__UFAL.CollabScore__Page__2026-02-19-170000
```

`--reference-predictions` takes the place of `--output`, and the folder may be called anything. `--force` overwrites it; `--image-cache` and `--skip-specification-pdf` do not apply. No network connection is needed.

```
collabscore-omr-2026-02-19__UFAL.CollabScore__Page__2026-02-19-170000/
├── prediction.json
└── pages/
    └── C006_0-p1/
        └── transcription.musicxml 📄
```

Export it into the `predictions/` folder of a Musibench workspace, beside a `datasets/UFAL.CollabScore`, and `musibench evaluate` takes it as it is. The folder name above is the one Musibench gives its own predictions; any name works.

`pages/` holds a page folder for every page of the dataset, named as in the dataset, with nothing but the prediction in it. `prediction.json` is the manifest of a prediction made outside Musibench (`"runner": "external"`), of the `Page` level of the test split, with `transcription.musicxml` as the only output. The model is called `collabscore-omr-2026-02-19`, and the prediction is dated when the system made it, which the repository records to the hour, not when the export ran. A `source` field, which Musibench ignores, names the repository, commit and folder the predictions come from.

The predictions are cut at their own page and system breaks, not at those of `pages.json`: their measures are not the reference's, since the system misses some. The page breaks are the edition's, because the system reads a score one image at a time. Its raw output in `dmos/` names the image of every page it read, and the export checks that each predicted page was read from the image of the dataset page it is written to, with the systems and measures recognised there. Each page is then sliced as the reference is, with the attributes in force at its start restated on its first measure. A key or clef the system got wrong on an earlier page is carried into the restated attributes, just as it carried them on when reading.

Musibench's numbers on these predictions are not the paper's, and should not be expected to be. The paper evaluates whole scores, and 23 of them; the export holds 20 scores, cut into pages, and every page restates the clef, key and time in force at its start, which changes what is counted. Most scores come out the same as in the paper, to the hundredth of a percent, and a few differ by several points, `R171_3`, `R165_*` and `C307_0` most. The paper's table also does not seem to come from one state of the repository: some of its scores match the files of `f40a3e1`, some match transcriptions the authors corrected only months later, and some match results from earlier predictions that the repository replaced in February 2026. No commit reproduces all of it, so the exact pairs of transcription and prediction behind each number are hard to pin down.

PhotoScore's predictions, the paper's other column, are in the repository as well, in `photoscore/`, but are not exported: they have no page breaks, and their system breaks are PhotoScore's own layout, so there is nothing to cut them at.
