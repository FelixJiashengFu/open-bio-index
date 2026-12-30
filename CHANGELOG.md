# Changelog

All notable releases and catalog milestones of **OpenBioIndex** are documented here.

## [v2.1.0] — 2026-12-29

### Compact index (`topicsVocab`)

`public/data/repos.json` keeps schema `v: 2` and adds a frequency-sorted `topicsVocab` string dictionary while encoding column 13 (`topics`) as integer indices (`23.04 MB` → `20.55 MB`). `public/data/repos_top.json` stays self-contained without `topicsVocab`. The web loader and merge scripts remain backward-compatible with raw string topic rows.

### Performance & code splitting

- Offload catalog JSON parsing and hydration to a chunked Web Worker with time-sliced main-thread fallback (`#30`).
- Remove unused per-row `searchMetaLower` strings and helper caches from catalog hydration (`#25`).
- Cache lazy pre-sorted `Int32Array` index orders per non-quality sort mode for `O(N)` masked scans on broad queries (`#26`).
- Lazy-load `weekly_changelog.json` on the Weekly tab so initial boot no longer blocks on digest payloads (`#31`).
- Lazy-load secondary views (`InsightsView`, `WeeklyView`, `Collections`, `LibraryView`, `CompareView`, `RepoDrawer`) behind error boundaries with retry support and single-file offline inlining (`#32`).

### Crawler reliability & throughput

- Add stdlib keep-alive HTTP/HTTPS connection pooling and bounded thread concurrency across institutional GitLab and WorkflowHub crawlers (`#27`).
- Run disjoint external crawlers concurrently in `weekly-sync.yml` (`#27`).
- Add bounded concurrency, adaptive rate-limit pacing with shared backoff, and larger adaptive GraphQL hydration batches in the GitHub crawler (`#28`).

### Accessibility & security

- Reuse `BilingualDescription` in `CompareView` description cells for accurate BCP 47 `lang` attributes (`#33`).
- Adopt `--border-control` on interactive discovery controls for stronger boundary contrast (`#34`).
- Portal `LiveAnnouncer` live regions to `document.body` so announcements remain audible while modals mark `#root` `inert` (`#35`).
- Replace prefix-only install command allowlists with synchronized full-string anchored regex templates in `scripts/normalizers.py` and `src/data/safeUrl.ts` (`#36`).

## [v2.0.0] — 2026-12-23

### Export migration

Web exports now identify each record's engagement unit in `metric`. Read the matching `stars`, `citations` or `likes` field. Other units are null in JSON and blank in CSV. Importers that assumed a numeric `stars` value on every row must handle this change. The compact catalog remains at schema v2.

### Performance, accessibility and data quality

- Ship 200 active records for the initial preview, then resolve searches and exports against the complete snapshot.
- Precompute chart data, reuse analytics between visits, and avoid repeated full scans during typing and pagination.
- Add screen-reader chart tables, localized metric and description labels, visible focus indicators and keyboard navigation in dialogs.
- Validate catalog links and installation text. Separate read-only collection and build steps from publication jobs.

### Discovery and comparison
- Updated the renamed OmniPath seed and its Chinese description to the canonical repository.
- Added 16 bilingual collections featuring 64 tools, plus 80 curated Chinese summaries.
- Added literal phrases, field and presence filters, negative conditions, interactive search examples and faster selective queries.
- Added local bookmarks, notes, saved searches, four-way comparisons and shareable links.
- Added a small first-load preview, a standalone offline build and keyboard-accessible drawers.
- Changed exports to separate stars, paper citations and model likes.

## [v1.0.0] — 2026-12-17

First release of OpenBioIndex, the biology counterpart of [OpenChemIndex](https://github.com/FelixJiashengFu/open-chem-index) and [OpenPhysIndex](https://github.com/FelixJiashengFu/open-phys-index).

### Catalog
- Biology taxonomy: 14 domains and 74 subfields, from genomics, transcriptomics and single-cell omics to structural biology, evolution, microbiome, ecology, systems and synthetic biology, biomedical genetics, bioimaging and neuroscience, AI for biology and workflow infrastructure.
- 12 platforms and 29 discovery channels. Biology-specific connectors: bio.tools, Bioconductor, CRAN task views, Galaxy ToolShed, nf-core, WorkflowHub, the Research Software Directories, Europe PMC software papers, bioRxiv and arXiv q-bio code links, Bioconda, Debian Med, Codeberg and institutional GitLab instances (Institut Pasteur, EMBL, EBI, LCSB, INRAE ForgeMIA, Inria …).
- GitHub topic search is sharded by creation date to get past the 1,000-result cap of the search API.
- External crawlers feed their GitHub links back into the GitHub crawler, so a repository linked from bio.tools, Bioconductor, PyPI or Zenodo keeps those provenance bits.
- Several Europe PMC papers about the same tool fold into one journal card.
- Biology homonym guards (`biome`, `cobra`, `evolution`, `pathway`, `yara`, genetic-algorithm trading bots, `brain` note apps, `assembly` tutorials, hospital-management apps, generic ML …) and a trusted-host bonus for life-science forges.
- 343 curated GitHub seeds and 30 non-GitHub seeds (BLAST+, Clustal Omega, MEGA, PLINK 1.9, MODELLER, ChimeraX, FSL, SPM, BUSCO, Bowtie …), all with curated Chinese summaries.
- Citation counts from bio.tools and journals are stored and shown as citations, not stars; Hugging Face counts are likes.

### Web atlas
- Nucleotide favicon (A, C, G, T) and biology domain icons.
- ZH↔EN biology synonym groups (单细胞 ↔ single-cell, 系统发育 ↔ phylogenetics, 宏基因组 ↔ metagenomics …) and a biology glossary for automatic bilingual descriptions.

### Tooling
- README and methodology documents are rendered from `docs/templates/*.tpl` with live catalog numbers; CI fails on drift.
- Biology benchmarks and trap lists in `verify_catalog.py`, `verify_methodology.py` and `verify_frontend.mjs`.
