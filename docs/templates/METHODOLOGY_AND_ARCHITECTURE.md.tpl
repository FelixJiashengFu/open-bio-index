# Methodology, Mathematical Foundations, and System Architecture

**English** · [简体中文](METHODOLOGY_AND_ARCHITECTURE.zh-CN.md) · [← Back to README](../README.md)

OpenBioIndex is a deterministic system for discovering, deduplicating and searching biology software. It spans **12 hosting platforms**, **{{sources_n}} discovery channels**, **{{domains_n}} biology domains** and **{{subs_n}} subfields**. Rankings do not rely on raw GitHub star counts or on single-tag queries. Every record in [`public/data/repos.json`](../public/data/repos.json) has passed the statistical, bitmask and deduplication invariants implemented in [`scripts/`](../scripts/) and [`src/`](../src/).

Every formula, threshold and measurement below is checked by the **21 automated checks** in [`scripts/verify_methodology.py`](../scripts/verify_methodology.py). [`scripts/check_math.mjs`](../scripts/check_math.mjs) parses every math expression with MathJax.

---

## Contents

1. [Discovery topology and {{sources_n}}-channel capture–recapture](#1-discovery-topology-and-{{sources_n}}-channel-capturerecapture)
2. [Homonym-resistant relevance scoring (`score_biology_relevance`)](#2-homonym-resistant-relevance-scoring-score_biology_relevance)
3. [Multi-label bitmask taxonomy, Shannon entropy and co-occurrence (`classify_repo`)](#3-multi-label-bitmask-taxonomy-shannon-entropy-and-co-occurrence-classify_repo)
4. [Normalized quality score, logarithmic saturation and exponential decay (`compute_quality_and_flags`)](#4-normalized-quality-score-logarithmic-saturation-and-exponential-decay-compute_quality_and_flags)
5. [Long-tail star concentration (Lorenz curve, Gini coefficient) and niche gems](#5-long-tail-star-concentration-lorenz-curve-gini-coefficient-and-niche-gems)
6. [Canonical identity and cross-platform deduplication (`merge_all_platforms`)](#6-canonical-identity-and-cross-platform-deduplication-merge_all_platforms)
7. [Columnar bitmask encoding and client-side retrieval (`loadCatalog.ts`, `searchEngine.ts`)](#7-columnar-bitmask-encoding-and-client-side-retrieval-loadcatalogts-searchenginets)
8. [Fault-tolerant weekly automation and the theory ↔ code ↔ check map](#8-fault-tolerant-weekly-automation-and-the-theory--code--check-map)

---

## 1. Discovery topology and {{sources_n}}-channel capture–recapture

Biology software is spread across many kinds of host:

- general code forges: `github`, `gitlab` (with Codeberg), `sourceforge`
- institutional forges at Institut Pasteur, EMBL, EBI, LCSB, SIB, INRAE and Inria (counted under `gitlab`)
- the R registries Bioconductor and CRAN (`bioconductor`)
- the ELIXIR registry bio.tools and the Research Software Directories (`biotools`)
- workflow hubs: Galaxy ToolShed, nf-core and WorkflowHub (`workflows`)
- language package registries: `conda-pypi` (Bioconda, PyPI, Spack, Debian Med), `julia-matlab`
- archive and AI hubs: `zenodo`, `huggingface`
- software papers indexed by Europe PMC: `journals`
- standalone lab and institute websites: `academic-web`

Each verified record $`r_i \in \mathcal{C}`$ carries a {{sources_n}}-bit provenance mask $`\sigma_i \in [1, 2^{ {{sources_n}} }-1]`$. Its bits record which discovery channels $`s \in \mathcal{S}`$ (`len(SOURCES) == {{sources_n}}`) found the record:

```math
\sigma_i = \sum_{k=0}^{|\mathcal{S}|-1} \mathbf{1}_{\{s_k \text{ recalled } r_i\}}\,2^k,
\qquad
c_i = \operatorname{popcount}(\sigma_i) \ge 1.
```

The live catalog has **{{total}}** verified tools: **{{gh}}** on GitHub and **{{non_gh}}** elsewhere. The capture–recapture multiplicity $`c_i`$ measures how well the channels complement each other:

- **{{ch1}} tools (`{{ch1_pct}}%`)** are found by a single channel ($`c_i = 1`$). Without that channel they would be missed. Examples are Bioconductor-only R packages, Galaxy wrappers and tools that exist only as a bio.tools entry or a lab page.
- **{{ch_multi}} tools (`{{ch_multi_pct}}%`)** are confirmed by two or more channels: {{ch2}} with $`c_i=2`$, {{ch3}} with $`c_i=3`$ and {{ch4p}} with $`c_i \ge 4`$.

The external crawlers also feed GitHub links back into the GitHub crawler (`channel_external_links`). A GitHub repository that is linked from bio.tools, Bioconductor, PyPI or Zenodo therefore keeps those provenance bits on its canonical card.

---

## 2. Homonym-resistant relevance scoring (`score_biology_relevance`)

Biology vocabulary collides with unrelated software all the time:

- `biome` (a JavaScript toolchain), `cobra` (a Go CLI library) and `pathway` (stream processing)
- `evolution` WhatsApp APIs and `yara` malware rules
- `genetic-algorithm` and evolutionary-computing optimisers, including trading bots
- "second `brain`" note apps and `neural` networks with no biology in them
- `assembly` language tutorials, `virus` scanners and `cell` spreadsheets
- generic machine-learning projects and hospital-management CRUD apps

[`score_biology_relevance`](../scripts/taxonomy.py) adds several kinds of evidence:

- a seed bypass (`120` points) and a fork penalty (`-50` points)
- negative boundary predicates (`TRAP_RE` plus contextual guards for evolutionary computing, generic machine learning and computing homonyms). Overriding a guard needs several distinct strong biology terms or a strict biology topic.
- a `+25` bonus for repositories on trusted life-science forges (`TRUSTED_BIO_HOSTS`: `gitlab.pasteur.fr`, `git.embl.de`, `gitlab.ebi.ac.uk`, `forgemia.inra.fr`, …)
- provenance and metadata evidence

```math
S_{\mathrm{rel}}(r) = \sum_{s \in \sigma(r)} w_s + w_{\mathrm{org}}\mathbf{1}_{\mathrm{org}} + w_{\mathrm{host}}\mathbf{1}_{\mathrm{trusted\ host}} + w_{\mathrm{topic}}\bigl(\lvert T \cap T_{\mathrm{strict}}\rvert\bigr) + w_{\mathrm{bio}}\bigl(\lvert U_{\mathrm{bio}}\rvert\bigr) + w_{\mathrm{meta}}(r).
```

Every repository in `FORBIDDEN_TRAPS` must be absent from the catalog. These include `biomejs/biome`, `spf13/cobra`, `EvolutionAPI/evolution-api`, `pathwaycom/pathway`, `VirusTotal/yara`, `electron/electron` and `ollama/ollama`. Unit tests ([`test_taxonomy.py`](../scripts/tests/test_taxonomy.py)) and catalog gates ([`verify_catalog.py`](../scripts/verify_catalog.py), and check #14 in [`verify_methodology.py`](../scripts/verify_methodology.py)) enforce this.

---

## 3. Multi-label bitmask taxonomy, Shannon entropy and co-occurrence (`classify_repo`)

Biology tools often cross field boundaries. For example, `omicverse/omicverse` spans `single-cell-spatial` and `transcriptomics-regulation`, and `nextstrain/ncov` spans `evolution-phylogenetics` and `microbiome-metagenomics`. OpenBioIndex stores domain membership as a {{domains_n}}-bit mask $`m_i^{\mathrm{dom}}`$ together with a primary domain index $`d_i^{\star}`$. They satisfy the membership invariant:

```math
m_i^{\mathrm{dom}} = \sum_{d \in D_i} 2^d \neq 0,
\qquad
\bigl(m_i^{\mathrm{dom}} \mathbin{\&} 2^{d_i^\star}\bigr) \neq 0.
```

Across all **{{total}}** entries and **{{subs_n}} subfields**, the domain assignments sum to $`\sum_{d} N_d = {{dom_assign_tex}}`$, or **{{avg_doms}} domains per tool**. With the domain proportions $`p_d = N_d / \sum_{k} N_k`$, the Shannon entropy is:

```math
H(D) = -\sum_{d} p_d \log_2 p_d = {{entropy}}\text{ bits}
\qquad
\left(\frac{H(D)}{\log_2 {{domains_n}}} = {{entropy_pct}}\%\text{ of maximum uniformity}\right).
```

A normalized entropy of $`{{entropy_pct}}\%`$ means coverage is balanced across the fields, from genomics, transcriptomics and single-cell omics through proteomics, structural biology, evolution, microbiome, ecology, systems and synthetic biology, biomedical genetics, imaging and neuroscience, AI for biology and workflow infrastructure to education.

---

## 4. Normalized quality score, logarithmic saturation and exponential decay (`compute_quality_and_flags`)

A Bioconductor package, a bio.tools entry with citations, a Galaxy wrapper, a Hugging Face model and a flagship GitHub library collect very different popularity signals. [`compute_quality_and_flags`](../scripts/taxonomy.py) maps them all onto one bounded score $`Q(r) \in [1.0, 100.0]`$:

```math
Q(r) = \operatorname{clip}_{[1,100]}\!\Bigl(I_p(s, d) + R(\Delta t) + H_{\mathrm{hyg}}(r) + P_{\mathrm{prov}}(r) - 18\,\mathbf{1}_{\mathrm{archived}}\Bigr).
```

### 4.1 Platform-specific impact compression $`I_p(s, d) \in [0, 45]`$

For a GitHub repository with $`s \ge 0`$ stars, impact grows logarithmically and saturates at $`45.0`$ points:

```math
I_{\mathrm{GH}}(s) = \min\!\bigl(45.0,\; 13.5\log_{10}(s + 1)\bigr),
\qquad
s^{\star} = 10^{45/13.5} - 1 \approx 2{,}153.43\text{ stars}.
```

Past the saturation point $`s^{\star} \approx 2{,}153`$ stars, extra stars add no impact. This stops very popular repositories from drowning out field-critical codes with $`200\text{–}2{,}000`$ stars. Other platforms combine stars or likes with log-scaled downloads ($`\log_{10}(d+1)`$) and curated-registry floors: `26–28` points for seeds, `18–20` points for Bioconductor, workflows and lab websites. For bio.tools and journals the stored count is citations, scored on a log scale with a `10–12` point floor.

### 4.2 Exponential recency decay $`R(\Delta t) \in [0, 22]`$

Maintenance credit decays smoothly with $`\Delta t \ge 0`$, the number of days since the last commit or release:

```math
R(\Delta t) = 22.0 \exp\!\left(-\frac{\Delta t}{365}\right),
\qquad
t_{1/2} = 365\ln 2 \approx 253.00\text{ days},
\qquad
R(365) = \frac{22}{e} \approx 8.093.
```

### 4.3 Hygiene, provenance and the archive penalty

- **Hygiene $`H_{\mathrm{hyg}} \in [0, 20]`$**: `8` points for a tagged release (`release_tag`), `6` for an explicit SPDX license and `6` for a description of at least 15 characters.
- **Provenance $`P_{\mathrm{prov}} \in [0, 13]`$**: $`\min(13.0, S_{\mathrm{rel}} / 10.0)`$.
- **Archive penalty**: `-18.0` points when `is_archived` is true. Check #4 verifies the exact value.

Across all {{total}} records, the quality scores span $`[{{q_min}}, {{q_max}}]`$ with median **{{q_median}}** and mean **{{q_mean}}**.

---

## 5. Long-tail star concentration (Lorenz curve, Gini coefficient) and niche gems

Order the GitHub repositories by non-decreasing stars, $`s_{(1)} \le s_{(2)} \le \dots \le s_{(N)}`$ with $`N = {{gh_tex}}`$. The Gini coefficient is then:

```math
G = \frac{\sum_{i=1}^{N} (2i - N - 1)\,s_{(i)}}{N \sum_{i=1}^{N} s_{(i)}} = {{gini}}.
```

The distribution is extremely skewed ($`G = {{gini}}`$). The **top 1% of repositories hold {{top1_pct}}% of all stars**, while **{{lt60_pct}}% of GitHub biology repositories have fewer than 60 stars**. This is why OpenBioIndex has a **niche gem** detector (`flags & 4`):

```math
\begin{aligned}
\mathrm{IsNicheGem}(r) \iff\; & \neg \mathrm{archived} \;\land\; s < 60 \;\land\; \bigl(\Delta t \le 365 \lor \mathrm{has\_release}\bigr) \\
& \land\; \bigl(S_{\mathrm{rel}} \ge 35 \lor \mathrm{curated\ signal}\bigr).
\end{aligned}
```

A curated signal is a seed, a JOSS paper, a biology-org membership, or an arXiv or bioRxiv code link. For records outside GitHub, the activity window extends to $`\Delta t \le 540`$ days. Bioconductor, workflow hubs and Zenodo count as active, citation platforms (bio.tools, journals) are excluded, and downloads must stay below $`d < 50{,}000`$. Across the live catalog, **{{niche}} tools (`{{niche_pct}}%`)** qualify as active niche gems.

---

## 6. Canonical identity and cross-platform deduplication (`merge_all_platforms`)

[`merge_all_platforms.py`](../scripts/merge_all_platforms.py) merges the crawls and seeds without creating duplicate cards. It uses two tiers of identity:

1. **GitHub slug.** [`extract_github_slug`](../scripts/normalizers.py) maps any GitHub URL (`https://www.github.com/scverse/scanpy.git`, `/releases/...`) to a lowercase `owner/repo` key and ignores routes that are not repositories (`topics`, `orgs`, `marketplace`). When a Bioconda, PyPI, Bioconductor, bio.tools, Galaxy, Zenodo or journal record points to an existing slug, it is folded into the GitHub record. Its channel bits (`src_mask`), install command (`prefer_install_cmd`), homepage and peer-review bit (`flags & 8`) carry over.
2. **DOI, URL and homepage.** Other records are also deduplicated by:
   - normalized DOI ([`extract_doi`](../scripts/normalizers.py))
   - canonical URL (`https://host/path`)
   - specific lab or project homepages
   - `(platform, id)` pairs

   [`normalizers.py`](../scripts/normalizers.py) also normalizes SPDX licenses (case-insensitive), language aliases and URLs. The catalog therefore has **zero duplicate `full_name` keys** across all $`{{total_tex}}`$ records (check #15).

---

## 7. Columnar bitmask encoding and client-side retrieval (`loadCatalog.ts`, `searchEngine.ts`)

The browser filters all {{total}} entries instantly with no backend server. `public/data/repos.json` packs each record into a **{{fields_n}}-element tuple**. Language (`langIdx`) and license (`licIdx`) are dictionary-encoded, and `flags`, `domMask` and `srcMask` are integer bitmasks. To keep the file small enough for a phone and every query fast, the merge caps the catalog at 100,000 entries (`MAX_CATALOG_ENTRIES` in [`merge_all_platforms.py`](../scripts/merge_all_platforms.py)). When the crawl finds more, it drops only GitHub repositories with 9 stars or fewer that were found by topic, README or organization search alone, weakest first. Seeds, curated lists, registry packages, papers and every non-GitHub entry are always kept. Measured on the live catalog:

- Columnar `repos.json` is **`{{repos_mb}} MB`**, compared with **`{{keyed_mb}} MB`** as keyed-object JSON. That is a **{{compression}}× compression ratio** (**{{savings_pct}}% smaller**, about `{{repos_gz_mb}} MB` over gzip).
- Client hydration ([`hydrateCatalog`](../src/data/loadCatalog.ts)) does the following:
  - lower-cases strings once
  - packs each record's own text (name, description, topics, curated Chinese) into ~1,024-record chunks. Records with CJK or other wide characters get chunks of their own, so the rest stays one-byte in V8
  - sanitizes URLs (`safeHttpUrl`)
  - caches mask expansions
  - merges `public/data/desc_zh.json` (`{{desc_zh_n}}` curated entries)
- Query execution ([`filterAndSortRepos`](../src/data/searchEngine.ts)) parses the structured operators `lang:`, `license:`, `platform:`, `domain:`, `stars:>`, `-negation` and `"exact"`. It expands ZH↔EN biology synonym groups (单细胞 ↔ single-cell, 系统发育 ↔ phylogenetics, 宏基因组 ↔ metagenomics, …) and applies bitwise `AND` predicates (`domMask & domBit`, `srcMask & srcBit`). Each term is compiled once per query. Its matches against domain, subfield, platform, registry and language labels become bitmasks. Its matches in record text come from one native scan per chunk, not one `includes` call per record: a single spelling uses `indexOf`, and a synonym group's spellings share one regular-expression pass. A variant that contains a shorter variant is skipped, because its hits are a subset. Synonym groups hold true synonyms only, so a named tool such as Nextflow or AlphaFold is never expanded into its whole field. [`verify_frontend.mjs`](../scripts/verify_frontend.mjs) times every benchmark query and domain filter three times. It fails the build if the median run of any query takes 60 ms or more.

---

## 8. Fault-tolerant weekly automation and the theory ↔ code ↔ check map

Every Monday at `03:00 UTC`, [`.github/workflows/weekly-sync.yml`](../.github/workflows/weekly-sync.yml) runs these steps:

1. Snapshot `public/data/{meta,repos}.json`.
2. Run the external crawlers:
   - [`crawl_science_ai.py`](../scripts/crawl_science_ai.py) for bio.tools, Bioconductor, CRAN, Galaxy, nf-core, WorkflowHub, RSD, Zenodo, Hugging Face and Europe PMC
   - [`crawl_forges_pkgs.py`](../scripts/crawl_forges_pkgs.py) for GitLab, Codeberg, the institutional forges and SourceForge
   - [`crawl_ecosystems_ext.py`](../scripts/crawl_ecosystems_ext.py) for Bioconda, PyPI, Spack, Debian Med, Julia and MATLAB

   Each connector fails on its own and keeps its last verified snapshot during an outage.
3. Run [`crawl_github_bio.py`](../scripts/crawl_github_bio.py). This includes the external-links channel.
4. Merge with `merge_all_platforms.py` (`--reclassify` in full mode). A circuit breaker aborts the sync if the catalog would drop below 85% of its previous size.
5. Enforce `verify_catalog.py` and `verify_methodology.py`.
6. Regenerate the deterministic SVGs and the README numbers, rebuild the Vite app and deploy to GitHub Pages.

| Concept / invariant | Expression / definition | Implementation | Automated check |
|---|---|---|---|
| Provenance bitmask | $`\sigma_i = \sum_{k} \mathbf{1}_k 2^k`$, $`\operatorname{popcount}(\sigma_i)\ge 1`$ | [`taxonomy.py`](../scripts/taxonomy.py) | [`verify_methodology.py`](../scripts/verify_methodology.py) #10, #18 |
| Homonym guards | Negative regex + evolutionary-computing/generic-ML/computing-homonym guards + trusted hosts | [`taxonomy.py`](../scripts/taxonomy.py) | [`test_taxonomy.py`](../scripts/tests/test_taxonomy.py), #14 |
| Multi-label bitmask | $`m_i^{\mathrm{dom}} \neq 0`$, $`(m_i^{\mathrm{dom}} \mathbin{\&} 2^{d_i^\star}) \neq 0`$ | [`taxonomy.py`](../scripts/taxonomy.py) | [`verify_methodology.py`](../scripts/verify_methodology.py) #9, #17 |
| Impact saturation | $`I_{\mathrm{GH}} = \min(45, 13.5\log_{10}(s+1))`$ ($`s^\star = 2{,}153`$) | [`taxonomy.py`](../scripts/taxonomy.py) | [`verify_methodology.py`](../scripts/verify_methodology.py) #1, #3 |
| Recency half-life | $`R(\Delta t) = 22 e^{-\Delta t/365}`$ ($`t_{1/2} = 253\text{ d}`$) | [`taxonomy.py`](../scripts/taxonomy.py) | [`verify_methodology.py`](../scripts/verify_methodology.py) #2, #4 |
| Star Lorenz & Gini | $`G = \frac{\sum (2i-N-1)s_{(i)}}{N\sum s_{(i)}} = {{gini}}`$ | [`InsightsView.tsx`](../src/components/InsightsView.tsx) | [`verify_methodology.py`](../scripts/verify_methodology.py) #11, #12 |
| Partition conservation | Platforms = languages = licenses = $`{{total_tex}}`$ | [`merge_all_platforms.py`](../scripts/merge_all_platforms.py) | [`verify_methodology.py`](../scripts/verify_methodology.py) #5–#7, #15 |
| Canonical dedup | `extract_github_slug` + DOI + normalized URL/homepage | [`normalizers.py`](../scripts/normalizers.py), [`merge_all_platforms.py`](../scripts/merge_all_platforms.py) | [`test_merge_dedup.py`](../scripts/tests/test_merge_dedup.py), #13 |
| Columnar retrieval | {{fields_n}}-column tuple (`{{compression}}×`), operators + bitmask filter (< 60 ms per query) | [`loadCatalog.ts`](../src/data/loadCatalog.ts), [`searchEngine.ts`](../src/data/searchEngine.ts) | [`verify_frontend.mjs`](../scripts/verify_frontend.mjs), #19 |
