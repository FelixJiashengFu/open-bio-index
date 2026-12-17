<div align="center">

<img src="docs/assets/logo.svg" width="96" alt="OpenBioIndex logo">

<h1>OpenBioIndex</h1>

<p><b>A weekly-updated, multi-platform atlas of open-source biology software</b><br>
12 platforms · 29 discovery channels · 14 domains · 74 subfields · bilingual ZH + EN search</p>

<p><b>English</b> · <a href="README.zh-CN.md">简体中文</a></p>

</div>

> **The first full crawl has not finished yet.** This page is a placeholder. The weekly sync workflow replaces it with the full generated README (catalog numbers, domain tables, figures and methodology) as soon as the first crawl passes verification.

## What this is

OpenBioIndex collects open-source biology, bioinformatics and computational-biology tools from GitHub and from where much of biology software actually lives: Bioconductor and CRAN, bio.tools, Galaxy ToolShed, nf-core and WorkflowHub, Bioconda, PyPI, Spack and Debian Med, GitLab and institutional forges, SourceForge, lab websites, Zenodo, Hugging Face, and software papers indexed by Europe PMC.

Every record is deduplicated across platforms, classified into 14 biology domains and 74 subfields, given a bilingual description, and ranked with a documented formula. Citation counts from bio.tools and journals are shown as citations, not stars.

## Layout

- `scripts/`: crawlers, cross-platform merge, verification gates, figure and doc rendering
- `data/`: discovery configuration, curated seeds and Chinese description shards
- `src/`: the React + Vite web atlas
- `docs/templates/`: README and methodology templates rendered from the live catalog

Sister projects: [OpenChemIndex](https://github.com/FelixJiashengFu/open-chem-index) · [OpenPhysIndex](https://github.com/FelixJiashengFu/open-phys-index).

License: [MIT](LICENSE).
