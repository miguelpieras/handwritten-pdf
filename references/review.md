# Independent appearance review

Use this procedure when the user requests judges. Respect the session's permissions for delegation. If independent reviewers are unavailable, say so and report only the checks actually completed.

- Give three independent agents the same neutral visual evidence. Use fresh contexts without the conversation history. Copy only the PNG files from the final `views` directory to a private folder with a neutral name. Its path must give no clue about the source or method. To make fresh views if they are missing, use `"$H" review "$output" -o "$work/views"`.
- Include all pages and detail views. For large documents let each reviewer inspect batches. Identify supplied inserts or required scales as context. Do not send the original, plan, file properties, other verdicts, a target result, or the renderer.
- Use this prompt with the absolute evidence path substituted.

> Inspect every page and close-up in FOLDER. Use the visible images only. Do not inspect other files or metadata. Do not change files or consult other reviewers. Classify the appearance as HUMAN if it looks like a person wrote it with a pen and scanned it, or AI if it looks artificially generated or mechanically simulated. There is no preferred answer. Give your overall vote, confidence, strongest evidence for both interpretations, and specific page numbers. Distinguish your first impression from your assessment of the details.

Count every vote on the same PDF. Keep a record of the hash in `report.json`. A majority means at least two of three. Check the result against the user’s requested target. Correct concrete defects before a new round. Avoid repeated votes on the same file to select a favorable outcome. Disclose the actual vote and any remaining defect. An appearance vote cannot establish who wrote a document. Keep the accepted PDF unchanged and compare its SHA-256 with the report.
