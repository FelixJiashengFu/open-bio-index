# Changelog

All notable releases and catalog milestones of **OpenBioIndex** are documented here.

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
