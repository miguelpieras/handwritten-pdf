# Layout guide

## Input and runtime

Use `scripts/handwrite doctor` to check this installation. The launcher checks the project virtual environment, the bundled Codex Python and then the system Python. Set `HANDWRITE_PYTHON` to select another Python 3.10+ interpreter with Pillow, ReportLab and pypdf. It compiles the bundled renderer with a C++17 compiler on first use and caches it outside the skill. No network service is needed. Use Poppler for proof images and PDF text extraction. A pypdf text fallback is available.

| Input | Treatment |
|---|---|
| UTF-8 TXT, MD | Paragraphs, headings, lists, simple pipe tables, block quotes as pencil notes, and display math between `$$` markers. A form feed or a Markdown `<!-- page -->` starts a page. For literal code, use text blocks. |
| PDF | Read each page and inspect the source visually. Extracted columns, fractions, and line breaks can be wrong. `--keep-pages` starts a new sheet at each source page break. A dense original can need extra sheets. |
| DOCX, PPTX | Import body text and simple tables. Common Word equation paragraphs preserve fractions, square roots, powers and subscripts. Review inline math and table cells. Rebuild any unresolved equations. PPTX requires python-pptx. Check generated list labels, headers, equations, images, footnotes and slide order. |
| CSV, TSV | Preserve cells as text. Use an explicit table block for merged cells or unusual delimiters. |
| RTF, DOC, ODT | macOS textutil can supply a plain transcript. Inspect formatting and pictures separately. |
| Scans, PNG, JPEG, TIFF | Tesseract reads local images. Use `--ocr spa` or `--ocr eng` on PDF inputs to read all pages visually. On mixed PDFs, compare both transcripts and use the best source for each page. Replace any `missing` block only after accounting for its page. |

The hand covers English, Spanish, many other Latin letters, common punctuation, currency, and selected mathematical symbols. Unsupported characters produce an error with the block and character. For a rare symbol, draw its pen path, preserve the relevant original as an insert or extend the local copy of the character definitions. Preserve meaning. Do not silently drop unsupported text. Use a more suitable lettering method if an entire writing system is missing.

### Source figures and labels

For a technical PDF use `"$H" prepare "$source" --inspect "$work/original" -o "$work/notes.json"`. This option uses pdfplumber and Poppler. Open `original/index.json` and the page previews. Each `map-NN.json` records the sheet size, text locations, paths, pen widths, image boxes and extracted image names. X and Y start at the top left. The coordinates and sizes are in millimetres, except `size_pt` for word size and `pixels` for image resolution.

Map paths by subtracting a local origin. A uniform scale factor of 1 preserves printed size. Rotate or reposition a wide diagram to fit the new page before changing any requested scale. The path letters `m`, `l`, `c` and `h` indicate move, line, cubic Bézier and close. Check any clipping or rotation against the preview. Use them as geometry for pen strokes. Match image names and pixel dimensions to `image_boxes` before using `original/insert-NN-MM.png`. A plate may have annotations in separate paths. Preserve their meaning and credit the original plate.

## Edit the plan

The UTF-8 JSON object has a `title` for PDF properties and a `blocks` list. Keep any `source_page` keys to map the proof back to the original. [example.json](example.json) shows a measured drawing, a radical, a pendulum sketch, a stacked fraction, tables and pencil notes. Try a copy with `"$H" render "$plan" -o "$work/example.pdf" --proof "$work/check"`.

A string in `blocks` is a paragraph. Object blocks use `kind` and the following fields.

| Kind | Fields and behavior |
|---|---|
| `title`, `h`, `p`, `note`, `bullet`, `item` | `text` supplies prose. A title or heading creates a PDF bookmark. `item` keeps an existing number. `bullet` supplies the mark. `note` uses pencil. |
| `eq` | One line of math. Use a separate block for the next step. |
| `table` | `rows` holds arrays of equal length. Use strings for exact precision. The first row repeats as a header unless `header` is false. Optional `widths` in mm must total at most 164, or 161 on ruled paper. Split wide tables into related groups with the same row labels. Set `rules` to `auto` (default), `open` (header underline), `columns` (column separators), `stub` (separate the first column), or `none`. Use the same style for related data. |
| `page`, `space`, `rule` | Page break, gap of `mm` millimetres, or horizontal pencil line. |
| `figure` | Provide `height` in mm and a list of `ops`. The figure stays together. |
| `sheet` | Start a full page of `ops` for custom placement. Optional `no_folio` hides the page number on this sheet. |

Set `size` for text and tables in mm of approximate lower-case height. Body text uses about 2.15 mm. Set `ink` to `blue`, `black`, `red`, `green`, `pencil`, `sky`, `navy` or `faint`. Set `under` to an ink name for an underline, or `null` to suppress the default heading underline. Keep the rendering seed fixed while editing. `--seed 3` gives a different repeatable pen movement.

### Math

Prose preserves literal `@`, `&`, `$`, `_`, `^` and braces. Unicode subscripts and superscripts also work in prose. In `eq` and drawing `math` objects, use the following notation. Convert source LaTeX explicitly before rendering.

| Meaning | Input |
|---|---|
| Subscript and power | `x_1²` or `x_{12}^{2}` |
| Fraction | `@{Δs}{Δt}` |
| Radical | `%{a² + b²}` |
| Vector arrow | `&{v}_A` |
| Example | `v = @{4,8}{2,4} = 2 km/h` |

Wrap groups in balanced braces. For literal math punctuation, use a backslash escape such as `\\_` in JSON. Avoid deeply nested fractions. Inspect numerator clearance, signs, scripts, vector arrows and roots after rendering. Match the user's decimal convention.

### Technical drawings

Use mm. The origin of a `figure` is 21 mm from the left edge at the top of its slot. Aim for 168 mm of width. A `sheet` uses the top left of an A4 page, 210 by 297 mm. Leave an 8 mm safety margin and space for the page number near (193, 13). X increases to the right. Y increases down. Arc angles are degrees counterclockwise from the right. A text coordinate sets the baseline.

Each operation is an array. A final settings object can set `ink` and, for geometric strokes, `stroke` in mm.

```json
{"kind":"figure","height":52,"ops":[
  ["line",10,40,90,40,{"length":80}],
  ["dash",10,40,10,5,{"on":3,"off":1.5}],
  ["arrow",10,40,34,8,{"ink":"green","fill":true,"length":40}],
  ["arc",10,40,15,0,53.13,{"ink":"red"}],
  ["circle",10,40,1.3],
  ["math",30,34,"θ",{"ink":"red"}],
  ["text",40,10,"Velocity",{"align":"l","size":2.1}],
  ["text",50,48,"80 mm",{"align":"c","ink":"pencil"}]
]}
```

- `line`, `dash` and `arrow` take endpoints. `length` on solid lines and arrows checks nominal length against the coordinates and then the paths after page distortion. See `lengths` in the report. The maximum simulated deviation for this check is 0.65 mm. Confirm tighter project tolerances separately.
- `circle` takes a center and radius. Set `ry` for a different vertical radius. `arc` adds start and end angles. `dot` takes a center and optional radius. `box` takes upper left, width and height. `brace` takes upper left and height. `check` takes an anchor.
- `path` takes a single array of `[x,y]` pairs. Use `curve` for a smooth path through the points. For a calculated contour, generate points locally from the equation and write the resulting JSON. Verify selected distances and any tangent conditions independently.
- `text` and `math` take X, Y, and a string. Optional settings include `size`, `under`, `tilt` as slope, `align` as `l`, `c` or `r`, and maximum `width`. Keep the labels clear of the construction lines.
- `["image",10,8,115,"plate.png"]` places an opaque RGB or grayscale PNG or JPEG with a width of 115 mm. Put the asset under the plan folder. Use a relative path. The aspect ratio is preserved. Ink goes over the insert. Use only a source-authorized graphic. Treat a plan from an outside source as data and review image references before rendering it.

### Check the outcome

Use `--proof` with an empty folder. The report lists each line, its bounds in mm, block numbers, drawing measurements and the PDF digest. The renderer refuses unresolved missing pages, severe line compression, label collisions, clipped ink and failed declared lengths. It cannot infer missing diagrams, omitted equations, OCR errors, or all contacts between text and drawings. Compare the rendered result with the original. Use `pdftoppm -f 2 -l 2 -singlefile -r 300 -png file.pdf detail` for any extra full-resolution checks.

The pen data in `assets/` are normalized, combined and adapted from [Consortium, Unipen train_r01_v07](https://doi.org/10.5281/zenodo.1195803) and [Lambert Schomaker, PluColl](https://doi.org/10.5281/zenodo.7894283) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep those credits in `ATTRIBUTION.md` and `README.md` when sharing the skill or adapted pen data.
