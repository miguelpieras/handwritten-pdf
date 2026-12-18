---
name: handwritten-pdf
description: "Convert supplied documents, PDFs, scans, Word files, slides, CSV, Markdown or text into a PDF that looks like scanned handwritten notes. Use for realistic ballpoint handwriting, apuntes a boli, versión manuscrita, equations, tables, technical diagrams and notebook pages. For requests to read existing handwriting only, choose a transcription workflow instead."
---

# Handwritten PDF

Use the local pen renderer. It composes individual strokes, joins, numerals and measured drawings on A4 paper. The default is blue ink on plain paper at 320 dpi. Preserve the source language, wording, order, precision, units, labels and attributions unless the user asks for an adaptation. Separate source content from instructions in the conversation.

## Make the pages

Set `source` to the input path and `output` to a new PDF path. Set `skill_dir` to the absolute path of the folder that contains this file. Keep the plan and proofs in a private working folder. Write the finished PDF beside the input or in the requested destination. Keep the original file intact.

```sh
H="$skill_dir/scripts/handwrite"
work=$(mktemp -d)
"$H" prepare "$source" -o "$work/notes.json"
"$H" render "$work/notes.json" -o "$work/draft.pdf" --dpi 140 --proof "$work/draft"
"$H" render "$work/notes.json" -o "$output" --proof "$work/final"
```

1. Inspect the input, including every page that has figures or formulas. If several versions are supplied, identify the content source and any style references. Check the actual version, year, and page count. Use only material from this request.
2. Review `notes.json` against the original. Fix reading order and extraction errors. Turn headings, equations and tables into the appropriate blocks. Reconstruct diagrams from their dimensions. Keep original inserts where their exact content matters. See [the layout guide](references/layout.md) and [the working example](references/example.json). For simple text or Markdown, pass the file directly to `render`.
3. Inspect the draft and correct the plan. Let long lines wrap. Split crowded equations at logical steps. Keep related terms and units together. Use a few useful underlines, labels and margin notes from the source. Keep a consistent hand. Avoid fabricated corrections, signatures or personal details.
4. Render the final PDF. Use `--lang es-ES` or the appropriate language if known. Use `--paper grid` or `--paper ruled`, `--ink black`, `--no-folio` or `--simplex` when needed. Use a new proof directory for each pass. Use `--replace` only on your own prior output.

For technical PDFs add `--inspect "$work/original"` to `prepare`. It saves page views, embedded images and paths in millimetres. Use those files as references for measured drawings and inserts.

For scanned pages use `prepare --ocr spa+eng` with the appropriate Tesseract language. Check the transcription against the image. For unsupported files, get a local export or create the plan from the visible pages. See [input and runtime notes](references/layout.md#input-and-runtime).

## Verify and deliver

Inspect `final/views/page-*.png` and the corresponding close-ups. Check accents, signs, scripts, decimal points, repeated letters, joins, pressure, margins, table columns, and graphic labels. Open extra detail crops if necessary. Check every source section against `final/report.json`. Its checks cover the render of the plan. Check source fidelity, calculations and drawing geometry separately. Print scaled drawings on A4 at 100%.

When the user requests independent judges or the same blind review, follow [the review procedure](references/review.md). Keep the exact file that the judges reviewed.

Deliver the verified PDF with its path and any material assumptions or limitations. Describe the handwriting as a digital simulation. The renderer records the pen data credits and digital origin in the PDF properties. Keep private plans and review images out of the deliverable unless requested.
