# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary readers are students of power and persuasion: people who want to learn how influence, manipulation, and strategy actually work, and to apply that understanding. They arrive by search for specific titles and authors more often than by brand.

Confirmed nuance: the incumbent copy is written defense-first ("protect your mind", ethics notice), while the primary reader is study-first. The user has deliberately left editorial framing to each surface rather than binding one sitewide stance.

## Product Purpose

PsychoSculpt is a curated digital library of dark psychology, power, persuasion, and human-behavior books, offered free in PDF and EPUB. It exists to put a well-chosen shelf of this material in one place, with enough context — categories, comparison, tactics, FAQ — for a reader to choose what to read next.

Success is audience reach: traffic, shares, and search visibility. Email-list growth and offer conversion are not the scoreboard.

## Positioning

A single curated destination for the dark-psychology and persuasion canon plus the behavioral-science titles around it, with instant free digital access and no payment. The value is editorial selection and reader-facing context (comparison table, manipulation playbook, topic taxonomy), not file volume.

## Operating Context

- Primary surface is `bookshop.html`: a single static HTML file with all CSS and JS inline; no build step, no framework.
- `slides/index.html` is a 3D book-shelf showcase kept as reference and extra customization for the bookshop, not the primary site.
- Published through Blogger, canonical URL `https://psychosculpt5.blogspot.com/`. The live site is currently in editing mode.
- Book requests submit through a Getform.io endpoint.
- Downloads unlock directly behind the sponsor-offer gate (CPALead / AdBlueMedia script in the page head). This gate is a permanent part of the product. There is no email, OTP, or account step.
- The "Request a Book" form works without an email address; the email field is optional.

## Capabilities and Constraints

- Catalogue grid of 21 real titles with covers, categories, formats, and a detail modal.
- Search, category filters, sort control, featured "Editor's Pick", mobile sticky bar.
- "Explore By Topic" cards (Dark Psychology, Mind Control, Power & Strategy, Persuasion, Behavioral Science, Mind Games, Human Nature, Human Behavior) each filter to a real catalogue category; their counts total the 21 live titles.
- Hero claims are "21 Books", "8 Categories", and "Free Always" and match the catalogue.
- Ratings, rating counts, and download totals in the page are hardcoded, not live data.
- Content blocks: manipulation tactics carousel, dark-triad explainer, persuasion-vs-manipulation guide, 7-tactic defense playbook, comparison table, 12-question FAQ, trust/standards section, safety notice with hotline.
- No payment flow exists or is planned; monetization is the sponsor-offer gate only.
- Provenance and redistribution rights of the PDF/EPUB files are deliberately unspecified. Future work must not assert a rights status or add licensing claims.

## Brand Commitments

- Name: PsychoSculpt (rendered as "PsychoSculpt Books"; footer reads "PsychoSculpt BOOKS.SHOP").
- Canonical identity is tied to the psychosculpt5 Blogger site and the `@psychosculpt` social handle.
- Copyright line reads 2026 and the standards section is dated October 2026.

## Evidence on Hand

- 27 cover images at `slides/covers/` and `slides/out/covers/`, plus thumbnails, generated from source covers.
- Book metadata at `slides/out/books.csv` and `slides/out/manifest.json` (id, title, author, category, cover, spine colors, description).
- A 21-title catalogue with real titles and authors (Jonathan Mind, Patrick King, Robert Greene, Gustave Le Bon, Joost Meerloo, Minna Lyons, David J. Lieberman, and others).
- Written editorial content: FAQ answers, defense playbook, comparison table, ethics/standards copy.
- Absent and must not be fabricated: testimonials, press mentions, verified download counts, rights documentation, analytics evidence, and any named customer or partner.

## Product Principles

1. Curation is the product. The shelf earns trust through what is excluded as much as what is included; growth should not dilute selection.
2. Free access, sponsor-funded. The offer gate stays, and no reader ever pays for a book.
3. Reach is the scoreboard. Favour discoverability, shareability, and search entry over list capture or gate friction.
4. Claims must match the catalogue. Book counts, download figures, and title counts stay truthful; aspirational numbers are not design copy.
5. Each surface owns its framing. The storefront can stay defense-first while study-first surfaces speak to power and persuasion readers; neither overrides the other.
