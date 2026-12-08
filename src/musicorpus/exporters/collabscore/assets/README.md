# CollabScore Dataset

This is the [CollabScore dataset](https://github.com/collabscore/dataset), repackaged into the [MusiCorpus](https://github.com/OmniOMR/musicorpus) format. CollabScore is an evaluation benchmark for Optical Music Recognition (OMR) of whole pages of printed music: scores by Camille Saint-Saëns (1835-1921) — mélodies, choruses, a motet, orchestral music — in their original 19th-century editions, digitised by the National Library of France (BnF) and published on [Gallica](https://gallica.bnf.fr). It was built by the [CollabScore project](https://collabscore.cnam.fr) and is described in:

> Philippe Rigaux, Bertrand Coüasnon, Christophe Guillotel-Nothmann, Fabien Guilloux, Aurélie Lemaitre. *The CollabScore Dataset. Towards Robust and Generalized OMR Evaluation.* DLfM 2026. https://hal.science/hal-05515751

The OMR system of the CollabScore project is evaluated against it in:

> Aurélie Lemaitre, Bertrand Coüasnon, Philippe Rigaux. *CollabScore OMR: A Hybrid System for Music Score Recognition.* 2026. https://hal.science/hal-05545419

This export holds **152 pages of 20 scores**, with the transcriptions that paper evaluated against.


## Which version of the dataset

The dataset is a git repository that is still being corrected, and has no releases. This export is of commit `f40a3e1` (4 March 2026), the last one before the OMR paper was submitted, so its transcriptions are the ones the paper evaluated against, and results on this export are comparable with the paper's. Later commits correct the transcriptions.

The repository lists 25 scores, and five of them are left out:

- `C446_0` (*Madrigal*) and `R042_0` have no reference transcription in the repository. The paper leaves them out too.
- `C437_0` (*Calme des nuits*) and `C438_0` (*Les fleurs et les arbres*), choruses with piano, are transcribed at this commit without the piano: the four voices are there, the piano accompaniment on every page is not. The authors added it later. The paper evaluates against these transcriptions as they are — the numbers of elements it reports for them are those of the voices alone — but a model that transcribes the piano it sees would be penalised for it, so they are left out of this export.
- `C449_0` (*Sérénade d'hiver*), a chorus for men's voices, has its two tenor parts transcribed under a treble clef an octave down, which the edition prints as a plain treble clef, so all their notes are an octave lower than the image shows. A model that transcribes what is printed would be charged for every one of them, so it is left out as well. The authors corrected it later.

Results on this export are therefore on 20 of the paper's 23 scores.


## Data structure

Every page has page-level data and no subdivisions:

```
UFAL.CollabScore/ 📚
├── musicorpus.json 🏛️
├── ...
│
└── C006_0-p1/ 📜
    ├── image.jpg 🖼️
    ├── transcription.musicxml 📄
    └── metadata.json 🏛️
```

**Page names** are `{score}-p{page}`, where `{score}` is the dataset's identifier of the score, e.g. `C006_0`, and `{page}` is the 1-based number of the page among the pages of music of that score, as the dataset numbers them. The first page of music is usually not the first page of the printed document, which opens with a title page: `C006_0-p1` is the second image of its Gallica document.

**`image.jpg`** is the page as the Gallica IIIF image server serves it, `.../full/max/0/default.jpg`, byte for byte. The server serves these at half the resolution of the digitisation, about 2300 by 3100 pixels. The images are in colour, and show the edge of the facing page and the binding where the scan does.

**`transcription.musicxml`** is the page cut out of the dataset's reference transcription of the whole score, `ground_truth/{score}.musicxml`. The transcriptions were made by hand by the CollabScore project, in a score editor; the files of this export were exported from Finale (10 scores) and Sibelius (1) in 2023, and the remaining 10, which the authors corrected in February 2026, from MuseScore Studio 4. The notes are as the dataset has them; in the cut:

- The attributes in force at the start of the page — divisions, key, time signature, clefs, transposition, the `<staff-details>` by which the score editor hides staves — are restated on its first measure, so that the page stands on its own. The time signature is marked `print-object="no"`, as the edition does not repeat it on a new page.
- The system breaks are those of the edition, see below, encoded with `<print new-system="yes">` and declared in `identification/encoding`.
- The `<credit>` texts (titles and the like) are dropped: they are positioned on the score editor's first page.
- Ties, slurs and other spanners that cross a page boundary are cut, as they are on paper.

**`metadata.json`** fills in what the sources state, and leaves the rest `null`. `title_description` is the dataset's identifier of the score followed by its title as the dataset lists it, e.g. `C006_0 [Dans les coins bleus]`, which is how the CollabScore OMR paper names the scores in its table of results. It is what tells which score a page is of, and pages can be grouped by it to compare with results reported per score. The holding institution, shelfmark, date of the edition and composer are the library's, from the record in the score's IIIF manifest: 14 scores are held by the Bibliothèque nationale de France (RISM `F-Pn`), 3 of them in the *Ancien fonds du Conservatoire*, which stays in the shelfmark, and 6 by the Médiathèque Hector Berlioz of the Paris Conservatoire (`CNSMDP`, with no RISM siglum given); the BnF digitised all of them. The composer is Saint-Saëns but for `C010_0`, *God save the King*, by Henry Carey. `page_number` is the page number printed in the edition, `link` the page on Gallica, and the notation is printed CWMN. Nobody has judged the clarity, the notation complexity or the kind of systems of the pages, and their physical size and resolution are not recorded, so those fields are `null`.

The transcriptions are the dataset's, errors included. One that bears on the page cut: the transcription of `C455_0` ends with an empty measure the edition does not have, which is on its last page, `C455_0-p12`.

The dataset also holds MEI transcriptions. They are not included: they are Verovio conversions of the MusicXML files, and the authors evaluate against the MusicXML.

No `layout.json` is provided.


### Where the pages and systems are

At this commit, the dataset does not say which measures each page holds. The MusicXML files have page and system breaks, but not all of them are the edition's: the files re-saved from MuseScore have its own layout, where a system of the edition that did not fit on MuseScore's page had its last measure wrapped onto a system, or a page, of its own. `C455_0` is printed on 12 pages and its file has 26.

The division into pages and systems was therefore settled separately, and is recorded with the exporter that built this dataset. Its sources were the MusicXML breaks and the IIIF annotations the dataset added in a later commit (`ef30b95`, whose transcriptions are those of this commit), which were drawn on the images but name some measures wrong. A break was taken where both put it; where they disagree, the bars were counted in the images, and for `C307_0`, which MuseScore laid out anew, the annotations were compared with the layout the authors later corrected by hand.


## Splits

`splits.json` puts every page into the `test` split; `train` and `validation` are empty. CollabScore is an evaluation benchmark and its authors evaluate on all of it. The pages are listed in the order of the dataset, score by score.


## Various

The images are publicly accessible from the Gallica IIIF server. The page `C006_0-p1` is `https://openapi.bnf.fr/iiif/image/v3/ark:/12148/bpt6k11620473/f2/full/max/0/default.jpg`; the identifiers of every score's Gallica document are in the dataset's `dataset.json` and in the IIIF manifests in its `iiif/` folder.


## Licensing

The CollabScore dataset is available under the [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0) licence, see `LICENSE.txt`, which is the licence file of the dataset repository. This export, being an adaptation of it, is under the same licence.

The images are reproductions of public-domain editions, digitised by the BnF and published on Gallica, whose reuse is subject to the [BnF conditions of reuse](https://www.bnf.fr/fr/conditions-de-reutilisations-des-donnees-de-la-bnf): non-commercial reuse is free with the credit *Source gallica.bnf.fr / BnF*, commercial reuse requires a licence from the BnF. The IIIF manifests mark each document `NoC-NC` or `NoC-CR` accordingly.
