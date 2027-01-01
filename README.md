<!-- GENERATED FILE: edit docs/templates/README.md.tpl and run `python scripts/render_docs.py`. Numbers are recomputed from public/data on every weekly sync. -->

<div align="center">

<img src="docs/assets/logo.svg" width="96" alt="OpenBioIndex logo">

<h1>OpenBioIndex</h1>

<p><b>A weekly-updated, multi-platform atlas of open-source biology software: genomics, transcriptomics, single-cell &amp; spatial omics, proteomics, structural biology, evolution, microbiome, ecology, systems &amp; synthetic biology, biomedical genetics, bioimaging &amp; neuroscience, and AI for biology</b><br>
87,468 verified tools · 12 platforms · 29 discovery channels · 15 domains · 81 subfields · bilingual ZH+EN search under 60 ms</p>

<p>
  <a href="https://felixjiashengfu.github.io/open-bio-index/"><img alt="Live Web Atlas" src="https://img.shields.io/badge/live%20atlas-87%2C468%20tools-7c3aed?style=flat-square"></a>
  <a href="#ecosystem-panorama-12-platforms"><img alt="platforms and channels" src="https://img.shields.io/badge/platforms-12%20%C2%B7%2029%20channels-0f766e?style=flat-square"></a>
  <a href="#15-biology-domains"><img alt="domains and subfields" src="https://img.shields.io/badge/domains-15%20%C2%B7%2081%20subfields-ea580c?style=flat-square"></a>
  <a href="docs/METHODOLOGY_AND_ARCHITECTURE.md"><img alt="21 methodology checks" src="https://img.shields.io/badge/methodology-21%20checks-15803d?style=flat-square"></a>
  <a href=".github/workflows/ci.yml"><img alt="CI python math frontend" src="https://img.shields.io/badge/CI-python%20%2B%20math%20%2B%20vite-2563eb?style=flat-square"></a>
  <a href="LICENSE"><img alt="License MIT" src="https://img.shields.io/badge/license-MIT-4f46e5?style=flat-square"></a>
</p>

<p><b>English</b> · <a href="README.zh-CN.md">简体中文</a></p>

<p align="center"><a href="https://github.com/FelixJiashengFu/open-bio-index#start-of-content" title="Open the repository and select Star at the top right"><img src=".github/star.svg" width="192" height="36" alt="Star on GitHub · open-bio-index"></a></p>

<p>
  <a href="https://felixjiashengfu.github.io/open-bio-index/"><strong>▶ Live Web Atlas</strong></a> ·
  <a href="#what-this-is">What This Is</a> ·
  <a href="#ecosystem-panorama-12-platforms">Ecosystem</a> ·
  <a href="#15-biology-domains">Domains</a> ·
  <a href="#mathematical--algorithmic-foundations">Methodology &amp; Math</a> ·
  <a href="#architecture--weekly-automation">Architecture</a> ·
  <a href="#quick-start--programmatic-usage">Quick Start</a> ·
  <a href="#verification-ci--license">Verification &amp; License</a>
</p>

<img src="docs/assets/hero-preview.svg" width="920" alt="Entry counts and shares for 15 biology fields, with a heatmap of the number of entries shared by each pair.">

<sub>Panel A shows shares of all 87,468 entries. An entry can belong to several fields. Both axes in B use the field numbers from A. Slashes mark self-comparisons.</sub>

</div>

---

## What This Is

Much of the software biologists rely on is not under GitHub's `bioinformatics` topic, and a large part of it is not on GitHub at all:

- **Bioconductor and CRAN.** Thousands of R packages for genomics, statistics and ecology (`DESeq2`, `limma`, `edgeR`, `phyloseq`, `vegan`) are released through these registries.
- **bio.tools.** The ELIXIR registry describes tens of thousands of tools and web services with EDAM terms and citation counts.
- **Workflow hubs.** Galaxy ToolShed wrappers, nf-core pipelines and WorkflowHub entries package tools into reproducible analyses.
- **Lab websites and SourceForge.** Classics such as `BLAST+`, `Clustal Omega`, `MEGA`, `PLINK 1.9`, `FSL`, `Bowtie` and `BBMap` are distributed from their own pages.
- **Package registries.** Bioconda, PyPI, Spack and Debian Med each hold a large share.
- **Papers, models and archives.** Software papers in Bioinformatics, NAR and Genome Biology (via Europe PMC), bioRxiv preprints with code, Zenodo DOIs and protein or single-cell models on Hugging Face.

Specialised low-star GitHub repositories stay invisible to lists sorted by stars.

**`OpenBioIndex`** puts all of them into one deduplicated atlas, synced every week. It adds bilingual (ZH + EN) descriptions, structured search operators, ZH↔EN biology synonyms, and a documented ranking formula. Citation counts from bio.tools and journals are shown as citations, not stars.

<table>
  <tr>
    <td align="center" width="25%"><h3>87,468</h3><sub>Verified biology tools<br>61,499 GitHub · 25,969 beyond GitHub</sub></td>
    <td align="center" width="25%"><h3>12 × 29</h3><sub>Populated platforms<br>× discovery channels</sub></td>
    <td align="center" width="25%"><h3>40,223</h3><sub>Active niche gems (&lt;60★)<br>from a G = 0.8523 long tail</sub></td>
    <td align="center" width="25%"><h3>&lt; 60 ms</h3><sub>Search latency gate (CI)<br>23.77 MB columnar index (1.81×)</sub></td>
  </tr>
</table>

| What you want to do | Entry point | What it gives you |
|---|---|---|
| **Explore and filter all 87,468 tools** | [**Live Web Atlas**](https://felixjiashengfu.github.io/open-bio-index/) (`src/`) | Search with `lang:`, `license:`, `platform:`, `stars:>` and `-negation`; ZH↔EN synonyms such as 单细胞 ↔ single-cell; 15 domains; 12 platforms; Lorenz and reliability analytics; CSV/JSON export |
| **Read the math & architecture notes** | [`docs/METHODOLOGY_AND_ARCHITECTURE.md`](docs/METHODOLOGY_AND_ARCHITECTURE.md) | Derivations from the 29-bit provenance mask and Gini $`G=0.8523`$ to $`s^\star=2{,}153\star`$ saturation, with 21 checks |
| **Query the compact index from code** | [`public/data/repos.json`](public/data/repos.json) · [`meta.json`](public/data/meta.json) | 21-column dictionary/bitmask schema (`1.81×` smaller than keyed JSON) plus 715 curated [`desc_zh.json`](public/data/desc_zh.json) summaries |
| **Suggest a missing biology tool or run a local sync** | [Submit issue](https://github.com/FelixJiashengFu/open-bio-index/issues/new?template=submit-repo.yml) · [`scripts/sync_refresh.py`](scripts/sync_refresh.py) | Submissions from any of the 12 forges or registries, plus a batched refresh |

Three engineering guarantees:

1. **Biology homonyms are rejected.** Biology words collide with unrelated software: `biome` (JS toolchain), `cobra` (Go CLI), `evolution` (WhatsApp API), `pathway` (stream processing), `yara` (malware rules), `genetic-algorithm` trading bots, `brain` note apps, `assembly` language tutorials and hospital-management CRUD apps. Every candidate passes [`score_biology_relevance`](scripts/taxonomy.py) with negative boundary guards. Trusted biology orgs, Bioconductor and bio.tools take precedence. Unit tests and catalog gates check this.
2. **Each tool appears once.** When a Bioconda, PyPI, Bioconductor, bio.tools, Galaxy, Zenodo or journal record shares a GitHub slug, DOI or specific homepage with another record, `merge_all_platforms.py` folds it into the canonical card. Several papers about the same tool fold into one journal card. Provenance bits, normalized licenses, install commands and peer-review flags carry over. The result has **zero duplicate `full_name` keys** across all 87,468 entries.
3. **Counts add up and outputs are deterministic.** Platform, language and license partitions each sum to exactly $`87{,}468`$. `scripts/gen_visuals.py` writes byte-identical SVG figures on every run.

---

## Find and compare software

**[Download the offline edition](https://github.com/FelixJiashengFu/open-bio-index/releases/latest/download/OpenBioIndex-offline.html)** · [Release notes](CHANGELOG.md)

Open **Collections** and try **Botanical collections**. Each of the 16 bilingual collections explains when to use four tools. **Compare set** puts them side by side. You can also pick up to four tools from different results or from a detail panel. Missing values reflect this snapshot. Check upstream for the current version and license.

- Search for `topic:visualization has:license` to require a tag and a recorded license. Use `"species distribution"` for a literal phrase in a single field. `name:` matches part of a name, `source:biotools` selects a discovery channel, and `-lang:java` excludes a language. Spaces combine conditions.
- Use `has:zh` for curated Chinese descriptions. Other presence checks include `has:release`, `has:homepage`, `has:topics` and `has:install`. Press **Ctrl/⌘ + K** to focus search or choose **Search syntax** to try a query.
- **Save search** keeps filters and sorting. **Save** bookmarks a tool by name across weekly refreshes. Your browser stores these lists and notes locally. Changing devices or clearing storage can remove access. The CSV and JSON exports exclude private notes.
- **Copy link** shares the current search, detail, collection or comparison on the hosted site. For example, `?tab=collections&set=botanical-records&ui=en` opens the collection above. The shared view uses the recipient’s current snapshot.

CSV and JSON exports separate stars, citations and likes. The `metric` field identifies the applicable unit. Inapplicable counters are empty in CSV and `null` in JSON.

## Ecosystem Panorama (12 Platforms)

<div align="center">
<img src="docs/assets/ecosystem-panorama.svg" width="920" alt="Platform counts on a logarithmic scale, with the ten most common language and license labels. 29.7% of entries come from outside GitHub.">
</div>

<!-- oci:sort-rows col=4 -->

| # | Platform ID | Integrated sources & coverage | Tools | Share |
|---:|---|---|---:|---:|
| 0 | `github` | 628 strict topics, 102 README queries, 298 biology orgs and labs, 18 awesome lists, JOSS, arXiv q-bio and bioRxiv code links, crates.io, npm, 451 curated seeds | **61,499** | 70.3% |
| 1 | `biotools` | ELIXIR bio.tools registry (cited or code-linked tools; citations stored as the impact signal) and the Research Software Directories | **8,534** | 9.8% |
| 2 | `conda-pypi` | Bioconda, PyPI, Spack and Debian Med via ecosyste.ms and the channels' own indexes | **7,537** | 8.6% |
| 3 | `workflows` | Galaxy ToolShed wrappers (by installs), nf-core pipelines and WorkflowHub workflows | **3,607** | 4.1% |
| 4 | `zenodo` | DOI-minted research software archives on Zenodo | **1,962** | 2.2% |
| 5 | `huggingface` | Protein, DNA, single-cell and pathology models and datasets | **1,520** | 1.7% |
| 6 | `bioconductor` | Bioconductor software and workflow packages with download scores, plus CRAN task views for omics, phylogenetics, epidemiology, medical imaging and ecology | **1,371** | 1.6% |
| 7 | `sourceforge` | Classic bioinformatics releases (`Bowtie`, `BBMap`, `Subread`, `RDP Classifier`) | **1,063** | 1.2% |
| 8 | `gitlab` | GitLab.com, Codeberg and institutional forges: Institut Pasteur, EMBL, EBI, LCSB, INRAE ForgeMIA, Inria, Helmholtz (`BUSCO`, `LAST`) | **200** | 0.2% |
| 9 | `journals` | Software papers from Bioinformatics, BMC Bioinformatics, NAR, Genome Biology, PLOS Computational Biology, GigaScience and others via Europe PMC (citations shown) | **121** | 0.1% |
| 10 | `julia-matlab` | Julia General registry (`BioJulia`, `Catalyst.jl`) and MATLAB File Exchange biology toolboxes | **31** | 0.0% |
| 11 | `academic-web` | Standalone lab and institute sites (`BLAST+`, `Clustal Omega`, `MEGA`, `PLINK 1.9`, `MODELLER`, `ChimeraX`, `FSL`, `SPM`) | **23** | 0.0% |

<!-- /oci:sort-rows -->

---

## 15 Biology Domains

Every entry carries a 15-bit domain bitmask (`domMask`) and a list of indices into the 81 subfields (`subIdxs`). Across the 87,468 entries there are **125,959** domain assignments in total, or **1.440 domains per tool**. The Shannon entropy is $`H = 3.515\text{ bits}`$, which is **90.0%** of $`\log_2 15`$:

<!-- oci:sort-rows col=5 -->

| # | Domain ID | Name · 名称 | Subfields | Tools | Landmark tools |
|---:|---|---|---:|---:|---|
| 1 | `bioinfo-infrastructure` | Bioinformatics Infrastructure & Workflows · 生物信息基础设施与工作流 | 6 | **29,850** | `Nextflow`, `Snakemake`, `Galaxy`, `Biopython`, `pysam`, `IGV` |
| 2 | `general-education` | General Biology, Education & Curated Lists · 通用生物、教学与资源导航 | 4 | **15,510** | `Opentrons`, `PyLabRobot`, tutorials, awesome lists |
| 3 | `imaging-neuroscience` | Bioimaging, Medical Imaging & Neuroscience · 生物成像、医学影像与神经科学 | 6 | **13,968** | `napari`, `Fiji`, `Cellpose`, `MONAI`, `MNE-Python`, `DeepLabCut` |
| 4 | `genomics-sequence` | Genomics & Sequence Analysis · 基因组与序列分析 | 6 | **11,093** | `minimap2`, `BWA`, `samtools`, `GATK`, `DeepVariant`, `SPAdes`, `hifiasm` |
| 5 | `transcriptomics-regulation` | Transcriptomics & Gene Regulation · 转录组与基因调控 | 6 | **9,825** | `salmon`, `STAR`, `DESeq2`, `MACS`, `deepTools`, `ViennaRNA` |
| 6 | `biomedical-genetics` | Biomedical Genetics, Cancer & Epidemiology · 医学遗传、肿瘤与流行病学 | 6 | **8,777** | `Hail`, `REGENIE`, `PLINK 2`, `cBioPortal`, `EpiNow2`, `MiXCR` |
| 7 | `microbiome-metagenomics` | Microbiome, Metagenomics & Virology · 微生物组、宏基因组与病毒学 | 5 | **5,749** | `QIIME 2`, `DADA2`, `Kraken 2`, `MetaPhlAn`, `CheckM2`, `GTDB-Tk` |
| 8 | `single-cell-spatial` | Single-Cell & Spatial Omics · 单细胞与空间组学 | 6 | **5,312** | `Scanpy`, `Seurat`, `scvi-tools`, `Squidpy`, `scVelo`, `CellRank` |
| 9 | `proteomics-metabolomics` | Proteomics, Metabolomics & Protein Function · 蛋白质组、代谢组与蛋白功能 | 4 | **4,858** | `OpenMS`, `DIA-NN`, `FragPipe`, `MZmine`, `xcms`, `InterProScan` |
| 10 | `structural-biology` | Structural Biology & Biomolecular Simulation · 结构生物学与生物分子模拟 | 5 | **4,272** | `AlphaFold`, `ColabFold`, `RFdiffusion`, `ProteinMPNN`, `OpenMM`, `RELION` |
| 11 | `ecology-biodiversity` | Ecology & Biodiversity · 生态学与生物多样性 | 5 | **4,130** | `vegan`, `rgbif`, `biomod2`, `BirdNET`, `MegaDetector`, `ctmm` |
| 12 | `evolution-phylogenetics` | Evolution, Phylogenetics & Population Genetics · 进化、系统发育与群体遗传 | 5 | **3,575** | `IQ-TREE`, `RAxML-NG`, `BEAST 2`, `msprime`, `SLiM`, `Nextstrain` |
| 13 | `systems-synthetic-biology` | Systems & Synthetic Biology · 系统生物学与合成生物学 | 5 | **3,507** | `COBRApy`, `libSBML`, `Tellurium`, `COPASI`, `PhysiCell`, `DNA Chisel` |
| 14 | `ml-ai-biology` | Machine Learning & AI for Biology · 生物学中的机器学习与人工智能 | 5 | **3,006** | `ESM`, `ProtTrans`, `Evo`, `scGPT`, `BioBERT`, `ProteinGym` |
| 15 | `drug-discovery-cheminformatics` | Drug Discovery & Cheminformatics · 药物发现与化学信息学 | 7 | **2,527** | `RDKit`, `AutoDock Vina`, `DiffDock`, `REINVENT4`, `OpenFF`, `AiZynthFinder` |

<!-- /oci:sort-rows -->

---

## Mathematical & Algorithmic Foundations

> **Full methodology**: [**`docs/METHODOLOGY_AND_ARCHITECTURE.md`**](docs/METHODOLOGY_AND_ARCHITECTURE.md) ([简体中文版](docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md)) derives every ranking equation, trap guard, deduplication rule and client retrieval bound. [`scripts/verify_methodology.py`](scripts/verify_methodology.py) backs it with **21 automated checks**.

<div align="center">
<img src="docs/assets/analytics-math-panels.svg" width="920" alt="GitHub star concentration (Gini 0.8523), source counts, impact and recency scores. The top 1% of GitHub repositories account for 42.8% of stars.">
</div>

### 1. Normalized quality score (`compute_quality_and_flags`)

Popularity signals differ across the 12 platforms. They are mapped onto one bounded score $`Q(r) \in [1.0, 100.0]`$ that combines:

- platform-calibrated impact $`I_p`$
- exponentially decaying maintenance recency $`R(\Delta t)`$
- engineering hygiene $`H_{\mathrm{hyg}} \in [0, 20]`$
- provenance $`P_{\mathrm{prov}} \in [0, 13]`$
- a fixed `-18` penalty for archived repositories

```math
Q(r) = \operatorname{clip}_{[1,100]}\!\Bigl(I_p(s, d) + 22\,e^{-\Delta t/365} + H_{\mathrm{hyg}}(r) + \min\!\bigl(13, \tfrac{1}{10}S_{\mathrm{rel}}\bigr) - 18\,\mathbf{1}_{\mathrm{arch}}\Bigr).
```

GitHub impact saturates at $`s^{\star} = 10^{45/13.5} - 1 \approx 2{,}153.43`$ stars, with $`I_{\mathrm{GH}}(s) = \min(45,\, 13.5\log_{10}(s+1))`$. Recency halves every $`t_{1/2} = 365\ln 2 \approx 253.00`$ days.

### 2. Star concentration (Gini $`G`$) and niche-gem detection

Across all $`N = 61{,}499`$ GitHub biology repositories, ordered by stars, the Gini coefficient shows extreme skew:

```math
G = \frac{\sum_{i=1}^{N}(2i - N - 1)\,s_{(i)}}{N\sum_{i=1}^{N} s_{(i)}} = 0.8523 \qquad (\text{top }1\% = 42.8\%\text{ of stars},\;\; s < 60\text{ accounts for }89.0\%).
```

Sorting by stars alone hides specialised lab codes. OpenBioIndex surfaces **40,223 active niche gems** (`46.0%` of the catalog) with this rule:

```math
\mathrm{IsNicheGem}(r) \iff \neg\mathrm{archived} \;\land\; s < 60 \;\land\; (\Delta t \le 365 \lor \mathrm{has\_release}) \;\land\; S_{\mathrm{rel}} \ge 35.
```

### 3. Channel overlap (capture–recapture)

Every record packs a 29-bit source mask $`\sigma_i`$:

- **68,358 entries (`78.2%`)** are found by one channel alone ($`\operatorname{popcount}(\sigma_i)=1`$).
- **19,110 entries (`21.8%`)** are confirmed by 2 to 12 independent channels: `13,188` by 2 channels, `3,849` by 3 and `2,073` by 4 or more.

---

## Architecture & Weekly Automation

<div align="center">
<img src="docs/assets/architecture-pipeline.svg" width="920" alt="Weekly data flow from 12 platforms through deduplication, classification and validation to the catalog, metadata, Chinese descriptions and changelog.">
</div>

| Path | Role & contents |
|---|---|
| [`scripts/taxonomy.py`](scripts/taxonomy.py) | 15 domains, 81 subfields, 12 platforms, 29 sources, trap guards, trusted biology orgs and quality scoring |
| [`scripts/crawl_github_bio.py`](scripts/crawl_github_bio.py) | GitHub crawler: topics with date sharding, README queries, orgs, awesome lists, JOSS, arXiv q-bio and bioRxiv code links, crates/npm, plus links found by the external crawlers |
| [`scripts/crawl_science_ai.py`](scripts/crawl_science_ai.py) · [`crawl_forges_pkgs.py`](scripts/crawl_forges_pkgs.py) · [`crawl_ecosystems_ext.py`](scripts/crawl_ecosystems_ext.py) | bio.tools, Bioconductor, CRAN, Galaxy ToolShed, nf-core, WorkflowHub, RSD, Zenodo, Hugging Face, Europe PMC; GitLab, Codeberg, institutional forges, SourceForge; Bioconda, PyPI, Spack, Debian Med, Julia and MATLAB |
| [`scripts/merge_all_platforms.py`](scripts/merge_all_platforms.py) · [`normalizers.py`](scripts/normalizers.py) | Cross-platform slug/DOI/homepage deduplication, journal-paper consolidation, SPDX/language/URL normalization and the 21-column JSON builder |
| [`scripts/verify_catalog.py`](scripts/verify_catalog.py) · [`verify_methodology.py`](scripts/verify_methodology.py) | Schema, hygiene and benchmark gate, plus 21 mathematical, conservation and empirical checks |
| [`scripts/gen_visuals.py`](scripts/gen_visuals.py) · [`render_docs.py`](scripts/render_docs.py) · [`check_math.mjs`](scripts/check_math.mjs) | Deterministic EN/ZH SVG figures (`docs/assets/`), README rendering from templates, MathJax and link linter |
| [`data/`](data/) · [`public/data/`](public/data/) | 451 GitHub seeds, 30 non-GitHub seeds, 628 strict topics, `repos.json` (`23.77 MB`), `meta.json`, `desc_zh.json` (`715` curated ZH) |
| [`src/`](src/) | React 19 + TypeScript + Tailwind v4 web atlas (insights view, Lorenz and license analytics, structured and ZH↔EN synonym search); WebGL2 glass controls from [Liquid Glass UI](https://github.com/bilalgursen/liquid-glass) (MIT, see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)) |
| [`.github/workflows/`](.github/workflows/) | [`ci.yml`](.github/workflows/ci.yml) (Python, MathJax, SVG and Vite checks) and [`weekly-sync.yml`](.github/workflows/weekly-sync.yml) (Monday `03:00 UTC` sync and Pages deploy) |

---

## Quick Start & Programmatic Usage

### Run the web atlas locally

```bash
git clone https://github.com/FelixJiashengFu/open-bio-index.git
cd open-bio-index
npm ci
npm run dev      # local Vite dev server
npm run build    # production bundle -> dist/
```

### Single-file offline edition

After installing dependencies, run `npm run offline` and open `.cache/open-bio-index-offline.html`. The snapshot embeds the entire catalog and interface. External project pages need a connection. Link sharing is hidden offline and local-file storage depends on the browser.

The weekly sync publishes a preview of the first 200 non-archived tools for the web catalog. Only a small sample is shown while the full catalog loads. Filtered links skip the preview. Run `npm test` to check the production build, loading, search and saved selections. Run `python scripts/check_collections.py --strict` to verify every featured tool.

### Full multi-platform crawl (needs `gh auth login` or `GITHUB_TOKEN`)

```bash
python3 -u scripts/crawl_science_ai.py --mode full        # bio.tools, Bioconductor, Galaxy, nf-core, Europe PMC ...
python3 -u scripts/crawl_forges_pkgs.py --mode full       # GitLab, Codeberg, institutional forges, SourceForge
python3 -u scripts/crawl_ecosystems_ext.py --mode full    # Bioconda, PyPI, Spack, Debian Med, Julia, MATLAB
python3 -u scripts/crawl_github_bio.py --mode full        # GitHub channels + external links
python3 -u scripts/merge_all_platforms.py --mode full --reclassify
python3 scripts/verify_catalog.py && python3 scripts/verify_methodology.py
python3 scripts/gen_visuals.py && python3 scripts/render_docs.py
```

Optional environment variables: `ZENODO_TOKEN` raises the Zenodo page size; `CRAWLER_USER_AGENT` overrides the generic crawler user agent. Europe PMC, bio.tools and Bioconductor need no key.

### Query `public/data/repos.json` in Python

```python
import json

meta = json.load(open("public/data/meta.json", encoding="utf-8"))
raw = json.load(open("public/data/repos.json", encoding="utf-8"))
fields = raw["fields"]  # 21 compact columns

sc_bit = 1 << next(i for i, d in enumerate(meta["domains"]) if d["id"] == "single-cell-spatial")
sc_tools = sorted(
    (dict(zip(fields, row)) for row in raw["rows"] if row[10] & sc_bit),
    key=lambda r: -r["quality"],
)
print(f"{len(sc_tools)} single-cell / spatial tools; top-1: {sc_tools[0]['fullName']} (Q={sc_tools[0]['quality']})")
```

---

## Verification, CI & License

```bash
# 1. Python taxonomy, trap-guard, connector, deduplication and seed tests
python3 -m unittest discover -s scripts/tests -v

# 2. Catalog integrity and cross-platform benchmark gate
python3 scripts/verify_catalog.py

# 3. 21 mathematical, conservation, Gini and seed-recall checks
python3 scripts/verify_methodology.py

# 3b. Every number in this README is rendered from docs/templates/*.tpl + public/data
python3 scripts/render_docs.py --check

# 4. Deterministic SVG generation and MathJax/link validation
python3 scripts/gen_visuals.py
(cd scripts && npm ci) && node scripts/check_math.mjs README.md README.zh-CN.md docs/METHODOLOGY_AND_ARCHITECTURE.md docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md

# 5. TypeScript build and client latency benchmark (< 60 ms per query)
npm run build && node scripts/verify_frontend.mjs
```

* **License**: [MIT License](LICENSE). Catalog entries link to upstream projects, which keep their own licenses.
* **Author**: **Fe** ([@FelixJiashengFu](https://github.com/FelixJiashengFu)) · sister projects [OpenChemIndex](https://github.com/FelixJiashengFu/open-chem-index) · [OpenPhysIndex](https://github.com/FelixJiashengFu/open-phys-index).
