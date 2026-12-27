# Learn the look

Fill `brand/DESIGN.md` from the brand's own website. It follows the open [DESIGN.md format](https://github.com/google-labs-code/design.md), so other design and coding tools can read it too.

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/site_design.py" <home page> <one product page>
```

The script reports the colors, fonts, corners and buttons the pages use, with counts. It does not run the page, so it can miss styles added in the browser. If it finds no colors or fonts, ask for a brand guide or a screenshot and leave the file for later.

Turn that evidence into decisions:

- **Primary** is the color of the main buttons and links, not the most common color. Black, white and grey usually win on count.
- Prefer a color the site has named, such as `--orange`, to one that only appears often. Ignore colors that belong to embedded tools or third-party logos.
- **Headline and body fonts** come from `h1`, `h2`, `p` and `body`. Ignore emoji and system fallback fonts.
- Use a value only if the report or a supplied brand guide contains it. Remove a line from the top block when there is no evidence for it. Never fill a gap with a typical value.
- Add colors such as `accent` or `surface` only when the site gives them a clear job.
- In the text, say what each color and font is for and when not to use it. Describe the look in plain words a designer would recognize.

A website shows what is live. It does not prove a rule. Mark each inferred role `(assumption)` in the text and list it under `Evidence`. Seeing a font or logo does not give permission to use it, so record the license as `unknown` unless it was supplied.

Check that nothing is left blank:

```sh
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/check_setup.py" --root . --visual
```

If Node is installed and the person wants a stricter check, they can run Google's validator: `npx @google/design.md lint brand/DESIGN.md`.
