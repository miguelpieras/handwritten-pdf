# Handwritten PDF

Turn a document into A4 pages that look like scanned pen notes. The local renderer varies pen pressure, speed, and the way adjacent strokes connect.

[![Before and after. On the left, a typeset ladder problem. On the right, the same diagram and calculation in simulated pen. A 3 m base and 4 m height give a 5 m ladder.](examples/before-after.png)](https://raw.githubusercontent.com/miguelpieras/handwritten-pdf/main/examples/before-after.png)

[Full-size PNG](https://raw.githubusercontent.com/miguelpieras/handwritten-pdf/main/examples/before-after.png) · [Ladder drawing plan](references/ladder.json) · [Layout guide](references/layout.md)

## Before and after

Compare both pages of a Spanish workshop notebook. The print and pen versions use the same [measurements, labels, and calculations](references/example.json).

| [Before · Typeset PDF](examples/workshop-before.pdf) | [After · Handwritten PDF](examples/workshop.pdf) |
| :---: | :---: |
| [![Page 1 in print. A scale drawing of a frame with sides of 60 and 80 cm and a 100 cm diagonal.](examples/frame-before.jpg)](examples/workshop-before.pdf) | [![Page 1 in pen. The same triangle, scale bar, square roots, and length table.](examples/frame.jpg)](examples/workshop.pdf) |
| [![Page 2 in print. A pendulum diagram, three time measurements, and the mean period.](examples/pendulum-before.jpg)](examples/workshop-before.pdf) | [![Page 2 in pen. The pendulum, observations, and a handwritten fraction for the mean period.](examples/pendulum.jpg)](examples/workshop.pdf) |

## Use it without installing a skill

Open a copy of this repository in Codex and attach a document. Try this prompt.

> Read SKILL.md in this folder and use the local renderer for the attached file. Keep the original text, numbers, and drawings. Check every page against the source. Save a separate PDF. Do not install the skill.

For an independent visual review, add **Run the three-judge review**. The [review procedure](references/review.md) uses page images and close-ups. The result is a judgment about appearance. Every PDF uses simulated handwriting and records its digital origin in the file properties.

## Run it from a terminal

Use Python 3.10 or later and a C++17 compiler. Install Poppler for page previews and PDF text extraction. For scans, add Tesseract and the language data for the source. The renderer needs no account or API key.

```sh
git clone https://github.com/miguelpieras/handwritten-pdf.git
cd handwritten-pdf
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./scripts/handwrite doctor
./scripts/handwrite render references/example.json --lang es-ES -o work/example.pdf --proof work/proof
```

Open `work/example.pdf`. The proof folder contains a full page image and a close-up for each page. The report lists the text, positions, checked lengths, and PDF checksum. Choose a new proof folder for each run.

To reproduce the pen drawing in the first image, run the following command. The image shows a close-up of the drawing on the A4 page.

```sh
./scripts/handwrite render references/ladder.json --lang en --dpi 400 --seed 4 -o work/ladder.pdf
```

The first run compiles the renderer and stores it in the user cache. Set `XDG_CACHE_HOME` to redirect the cache. Use `HANDWRITE_PYTHON` to select a Python interpreter.

## Convert a document

For text and Markdown, render the file directly. This example uses black ink and ruled paper.

```sh
./scripts/handwrite render notes.md --paper ruled --ink black -o work/notes.pdf
```

For a technical PDF, inspect the source before rendering. The first command extracts text and saves previews, embedded images, and drawing coordinates. Review `work/plan.json` against the page images. Add any missing formulas or diagrams with the [layout guide](references/layout.md).

```sh
./scripts/handwrite prepare source.pdf --inspect work/original -o work/plan.json
./scripts/handwrite render work/plan.json -o work/notes-final.pdf --proof work/final
```

| Input | What to check |
| --- | --- |
| PDF | Column order, equations, tables, and diagrams. Use `--keep-pages` to start a new sheet at each source page break. |
| Scans and photos | Add `--ocr eng` for English or `--ocr spa` for Spanish. Compare numbers and signs with the original. |
| Word and PowerPoint | Check images, generated list numbers, footnotes, and equations. |
| CSV and TSV | Check column widths, decimal marks, and the header row. |
| Text and Markdown | Inspect headings, list items, and line breaks. |
| JSON layout | Specify text, tables, math, images, and drawings in millimetres. |

The default is blue ink on plain A4 paper at 320 dpi. Use `--dpi 140` for a draft, `--paper grid` for graph paper, or `--simplex` to remove the faint writing from the reverse side. The pen supports Latin text and common math symbols. Unsupported characters require a manual layout choice.

## Check the result

- Compare the final PDF with the original. Automatic checks cover the layout plan. OCR errors and omitted diagrams still need a visual check.
- For a drawing to scale, print the A4 page at 100% and check the scale bar.
- Keep source documents and proof images private. The `work/` folder is excluded from Git.
- Run the local tests with `.venv/bin/python -m unittest discover -s tests -v`.

## License

The code has the [MIT license](LICENSE). The pen data in [assets](assets) is adapted from UNIPEN and PluColl and stays under CC BY 4.0. Keep the [dataset credits](ATTRIBUTION.md) when you share it.
