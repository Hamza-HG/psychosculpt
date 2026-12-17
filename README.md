# PsychoSculpt Books

A curated, static digital library of dark psychology, persuasion, power, and human-behavior books. The primary surface is a single self-contained storefront (`bookshop.html`), with an interactive 3D bookshelf (`slides/index.html`) embedded as a hero/feature. There is no build step, framework, or backend.

## What's in this project

```
.
├── bookshop.html                 # Main storefront: catalogue, search, filters, modals, FAQ, request form
├── slides/
│   ├── index.html                # 3D book-shelf showcase (embedded via iframe in bookshop.html)
│   ├── covers/                   # Cover images (WebP)
│   ├── thumbs/                   # Thumbnail images (WebP)
│   └── out/                      # Generated metadata: books.csv, manifest.json, embed.json
├── PRODUCT.md                    # Product brief: audience, positioning, capabilities, constraints
├── psychosculpt_reveal.py        # Optional Python script that renders a 15s cinematic logo-reveal video (4K)
├── PsychoSculpt Emblem in Crimson and Ivory.png   # Logo used by the reveal script
└── Duality of Mind and Knowledge.png              # Brand image used in bookshop.html
```

## Features

- Catalogue of 21 books with covers, categories, formats, and a detail modal.
- Search, category filters, sort control, featured "Editor's Pick", and a mobile sticky bar.
- "Explore By Topic" cards, manipulation-tactics carousel, comparison table, defense playbook, and FAQ.
- Book-request form (Getform.io) with an optional email field.
- Sponsor-offer download gate (CPALead / AdBlueMedia) — a permanent part of the product.
- 3D bookshelf view that can open the matching book modal in the storefront.

## Requirements

- **Storefront / 3D shelf:** any modern browser. No dependencies, no build step.
- **Logo-reveal script (optional):**
  - Python 3.9+
  - `pillow` and `numpy`: `pip install pillow numpy`
  - FFmpeg on your `PATH` (Debian/Ubuntu: `sudo apt install ffmpeg`, macOS: `brew install ffmpeg`, Windows: `winget install ffmpeg`)

## Run the site locally

Because the storefront loads the 3D shelf through an iframe and uses external fonts/scripts, serving over HTTP is recommended:

```bash
# from the project folder
python3 -m http.server 8000
```

Then open <http://localhost:8000/bookshop.html>.

You can also open `bookshop.html` directly in a browser (`file://`), though external scripts, fonts, and remote cover images require an internet connection.

To view the 3D shelf on its own: <http://localhost:8000/slides/index.html>.

## Run the logo-reveal renderer (optional)

```bash
pip install pillow numpy
# FFmpeg must be installed and available as `ffmpeg`
python3 psychosculpt_reveal.py
```

Outputs go next to the script:

- `psychosculpt_reveal.mp4` — 15-second 3840×2160 video
- `_frames/` — intermediate PNG frames
- `_audio.wav` — synthesized soundtrack

`_frames/`, `_audio.wav`, and `*.mp4` are ignored by Git. The script looks for DejaVu/Liberation/FreeSerif fonts in `/usr/share/fonts/` (Linux) and falls back to Pillow's default font if none are found.

## Deploying inside an existing repository subfolder

All internal links are relative, so the project can live in a subfolder such as `psychosculpt/`:

- `bookshop.html` loads `slides/index.html` and the two PNGs with relative paths — keep those files as siblings.
- `slides/index.html` falls back to `../bookshop.html#books` when opened standalone — keep `slides/` directly under `bookshop.html`.
- No absolute filesystem paths are used at runtime in the shipped HTML.

For GitHub Pages, enable Pages on the repository and point visitors to `/<subfolder>/bookshop.html`.

> **Note:** this folder is currently its own Git repository (`origin` → `https://github.com/Hamza-HG/psychosculpt.git`). If you are copying it into a *different* repository as a subfolder, remove the inner `.git/` directory first, otherwise Git will treat it as a nested repo/submodule.

## External services & identifiers

The static HTML references these third-party services (all public client-side values, not server secrets):

- CPALead / AdBlueMedia sponsor-gate script and site ID in the `<head>` of `bookshop.html`.
- Getform.io form endpoint (`https://getform.io/f/...`) for book requests.
- Remote cover images hosted on `i.postimg.cc` and `i.ibb.co`, Google Fonts, and cdnjs.
- Canonical site: `https://psychosculpt5.blogspot.com/`.

No `.env` files or private API keys are present.

## Scripts and data provenance

- `slides/out/manifest.json`, `books.csv`, and `embed.json` are generated metadata/embedded-cover data (manifest notes `generated_by: tools/build_covers.py`, which is not included here). The duplicate `slides/out/covers` and `slides/out/thumbs` copies were removed; `slides/covers` and `slides/thumbs` remain the single source of cover/thumbnail images.
- The PDF/EPUB distribution rights of the listed books are unspecified; do not add licensing claims without verification.
