<!-- GENERATED FILE: edit docs/templates/README.zh-CN.md.tpl and run `python scripts/render_docs.py`. Numbers are recomputed from public/data on every weekly sync. -->

<div align="center">

<img src="docs/assets/logo.svg" width="96" alt="OpenBioIndex logo">

<h1>OpenBioIndex · 全球多平台开源生物软件图谱</h1>

<p><b>每周自动更新的开源生物软件全景图谱：基因组、转录组、单细胞与空间组学、蛋白质组与代谢组、结构生物学、进化与群体遗传、微生物组、生态学、系统与合成生物学、医学遗传、生物成像与神经科学、生物 AI</b><br>
87,468 个已核验工具 · 12 大平台 · 29 条发现通道 · 15 大生物学科 · 81 个子方向 · 中英双语检索（单次查询 &lt; 60 ms）</p>

<p>
  <a href="https://felixjiashengfu.github.io/open-bio-index/"><img alt="在线图谱 87,468 工具" src="https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E5%9B%BE%E8%B0%B1-87%2C468%20%E5%B7%A5%E5%85%B7-7c3aed?style=flat-square"></a>
  <a href="#生态全景12-大代码与科研平台"><img alt="平台与通道" src="https://img.shields.io/badge/%E8%A6%86%E7%9B%96%E5%B9%B3%E5%8F%B0-12%20%C2%B7%2029%20%E9%80%9A%E9%81%93-0f766e?style=flat-square"></a>
  <a href="#15-大生物学科"><img alt="学科与子方向" src="https://img.shields.io/badge/%E7%94%9F%E7%89%A9%E5%AD%A6%E7%A7%91-15%20%C2%B7%2081%20%E5%AD%90%E6%96%B9%E5%90%91-ea580c?style=flat-square"></a>
  <a href="docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md"><img alt="21 项数理核验" src="https://img.shields.io/badge/%E6%95%B0%E7%90%86%E6%A0%B8%E9%AA%8C-21%20%E9%A1%B9-15803d?style=flat-square"></a>
  <a href=".github/workflows/ci.yml"><img alt="CI 自动化验证" src="https://img.shields.io/badge/CI-Python%20%2B%20MathJax%20%2B%20Vite-2563eb?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT 开源协议" src="https://img.shields.io/badge/%E5%8D%8F%E8%AE%AE-MIT-4f46e5?style=flat-square"></a>
</p>

<p><a href="README.md">English</a> · <b>简体中文</b></p>

<p align="center"><a href="https://github.com/FelixJiashengFu/open-bio-index#start-of-content" title="打开仓库后，点击右上角的 Star"><img src=".github/star-zh.svg" width="182" height="36" alt="在 GitHub 点星 · open-bio-index"></a></p>

<p>
  <a href="https://felixjiashengfu.github.io/open-bio-index/"><strong>▶ 在线网页图谱</strong></a> ·
  <a href="#项目简介">项目简介</a> ·
  <a href="#生态全景12-大代码与科研平台">生态全景</a> ·
  <a href="#15-大生物学科">学科分类</a> ·
  <a href="#数理模型与核心算法">数理与方法论</a> ·
  <a href="#系统架构与每周自动同步">架构与流水线</a> ·
  <a href="#快速开始与编程调用">快速开始</a> ·
  <a href="#自动化校验ci-与开源协议">校验与协议</a>
</p>

<img src="docs/assets/hero-preview.zh.svg" width="920" alt="各学科的收录量和学科交集。条形图列出 15 个学科的数量与占比，热图显示每对学科共有的条目数。">

<sub>图 A 的占比以全库 87,468 条记录为分母，同一条记录可归入多个学科。图 B 的行列沿用图 A 的学科编号，斜线表示同一学科。</sub>

</div>

---

## 项目简介

生物学研究依赖的大量软件并不挂在 GitHub 的 `bioinformatics` 话题下，很大一部分甚至根本不在 GitHub 上：

- **Bioconductor 与 CRAN**：数千个用于基因组学、统计与生态学的 R 包（`DESeq2`、`limma`、`edgeR`、`phyloseq`、`vegan`）通过这两个注册表发布。
- **bio.tools**：ELIXIR 的工具注册表用 EDAM 术语描述了数万个工具与网络服务，并带有引用次数。
- **工作流平台**：Galaxy ToolShed 封装、nf-core 流程与 WorkflowHub 条目把工具打包成可复现的分析。
- **课题组网站与 SourceForge**：`BLAST+`、`Clustal Omega`、`MEGA`、`PLINK 1.9`、`FSL`、`Bowtie`、`BBMap` 等经典程序从各自页面发布。
- **软件包仓库**：Bioconda、PyPI、Spack 与 Debian Med 各占相当比例。
- **论文、模型与存档**：Bioinformatics、NAR、Genome Biology 等期刊的软件论文（经 Europe PMC）、附代码的 bioRxiv 预印本、Zenodo DOI，以及 Hugging Face 上的蛋白质与单细胞模型。

那些低星标的专业 GitHub 仓库，按星标排序的清单也看不到。

**`OpenBioIndex`** 把以上来源汇成一个去重、每周同步的图谱，提供中英双语简介、结构化检索运算符、中英生物同义词，以及有公开文档的排序公式。bio.tools 与期刊的引用次数按“引用”显示，不当作星标。

<table>
  <tr>
    <td align="center" width="25%"><h3>87,468</h3><sub>已核验生物工具<br>61,499 个 GitHub · 25,969 个 GitHub 之外</sub></td>
    <td align="center" width="25%"><h3>12 × 29</h3><sub>有收录的平台<br>× 发现通道</sub></td>
    <td align="center" width="25%"><h3>40,223</h3><sub>活跃小众宝藏（&lt;60★）<br>来自 G = 0.8523 的长尾</sub></td>
    <td align="center" width="25%"><h3>&lt; 60 ms</h3><sub>CI 检索延迟门槛<br>23.77 MB 列式索引（1.81×）</sub></td>
  </tr>
</table>

| 你想做什么 | 入口 | 能得到什么 |
|---|---|---|
| **交互式浏览并筛选全部 87,468 个工具** | [**在线网页图谱**](https://felixjiashengfu.github.io/open-bio-index/)（`src/`） | 支持 `lang:`、`license:`、`platform:`、`stars:>`、`-排除词`；中英同义词（如 单细胞 ↔ single-cell）；15 大学科、12 个平台；洛伦兹曲线与可靠性分析；CSV/JSON 导出 |
| **阅读 8 章数理与架构说明** | [`docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md`](docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md) | 从 29 位来源掩码、基尼系数 $`G=0.8523`$ 到 $`s^\star=2{,}153\star`$ 饱和点的推导，附 21 项核验 |
| **在代码中查询紧凑索引** | [`public/data/repos.json`](public/data/repos.json) · [`meta.json`](public/data/meta.json) | 21 列字典/位掩码结构（比键值 JSON 小 `1.81×`），外加 715 条 [`desc_zh.json`](public/data/desc_zh.json) 中文简介 |
| **推荐遗漏的生物工具或本地同步** | [提交 Issue](https://github.com/FelixJiashengFu/open-bio-index/issues/new?template=submit-repo.yml) · [`scripts/sync_refresh.py`](scripts/sync_refresh.py) | 接受来自 12 个代码平台或注册表的推荐，并支持批量刷新 |

三项工程保证：

1. **拒绝生物同名词误收**：生物词汇常与无关软件撞名，如 `biome`（JS 工具链）、`cobra`（Go 命令行库）、`evolution`（WhatsApp 接口）、`pathway`（流处理）、`yara`（恶意软件规则）、`genetic-algorithm` 交易机器人、`brain` 笔记应用、`assembly` 汇编语言教程以及医院管理系统。每个候选都要经过 [`score_biology_relevance`](scripts/taxonomy.py) 的负边界守卫；可信生物组织、Bioconductor 与 bio.tools 优先。单元测试与目录门禁会检查这一点。
2. **每个工具只出现一次**：当 Bioconda、PyPI、Bioconductor、bio.tools、Galaxy、Zenodo 或期刊记录与其他记录共享 GitHub 仓库名、DOI 或专属主页时，`merge_all_platforms.py` 把它并入同一张卡片；同一工具的多篇论文合并为一张期刊卡片。来源位、规范化许可证、安装命令与同行评审标记一并保留。全部 87,468 条记录中 **`full_name` 重复数为零**。
3. **数量守恒、输出确定**：平台、语言、许可证三种划分各自精确加总为 $`87{,}468`$；`scripts/gen_visuals.py` 每次运行都生成逐字节相同的 SVG 图。

---

## 找工具与做对比

**[下载单文件离线版](https://github.com/FelixJiashengFu/open-bio-index/releases/latest/download/OpenBioIndex-offline.html)** · [版本说明](CHANGELOG.md)

从「精选专题」打开「植物标本」，点「对比本组」即可查看四个工具的适用场景、平台、许可证、版本和收录来源。全站有 16 个双语专题。也可以从不同搜索结果或详情中自选最多四项进行对比。缺失的字段代表本期没有对应信息，使用前请核对上游项目的当前版本与许可。

- 试试 `topic:visualization has:license`，筛出带指定标签并且有许可信息的记录。用 `"species distribution"` 在单个字段内匹配连续短语。`name:` 匹配名称片段，`source:biotools` 限定收录来源，`-lang:java` 排除指定语言。多个条件用空格隔开。
- `has:zh` 查找已收录人工中文简介的工具。还可使用 `has:release`、`has:homepage`、`has:topics` 和 `has:install`。按 **Ctrl/⌘ + K** 聚焦搜索框，点「搜索语法」可以直接试用示例。
- 「保存搜索」保留筛选和排序，「收藏」按名称跨周跟踪工具。收藏、搜索和笔记保存在当前浏览器，清除存储或更换设备后可能无法访问。导出 CSV 或 JSON 时不会包含私人笔记。
- 网页版的「复制链接」可以分享查询、详情、专题或对比。比如 `?tab=collections&set=botanical-records&ui=zh` 可打开上述专题。收件人看到的记录取决于打开链接时的目录快照。

导出文件将星标、论文引用和点赞分列，`metric` 标出适用的指标。其余指标在 CSV 中留空，在 JSON 中设为 `null`。

## 生态全景（12 大代码与科研平台）

<div align="center">
<img src="docs/assets/ecosystem-panorama.zh.svg" width="920" alt="各平台收录量（对数刻度），以及最常见的十种语言和许可证标注。29.7% 的条目来自 GitHub 之外。">
</div>

<!-- oci:sort-rows col=4 -->

| # | 平台 ID | 集成来源与覆盖范围 | 工具数 | 占比 |
|---:|---|---|---:|---:|
| 0 | `github` | 628 个严格话题、102 条 README 查询、298 个生物组织与课题组、18 个 awesome 清单、JOSS、arXiv q-bio 与 bioRxiv 代码链接、crates.io、npm、451 个人工种子 | **61,499** | 70.3% |
| 1 | `biotools` | ELIXIR bio.tools 注册表（有引用或有代码链接的工具，引用次数作为影响力信号）与 Research Software Directory | **8,534** | 9.8% |
| 2 | `conda-pypi` | 经 ecosyste.ms 与各频道索引汇总的 Bioconda、PyPI、Spack 与 Debian Med | **7,537** | 8.6% |
| 3 | `workflows` | Galaxy ToolShed 封装（按安装量）、nf-core 流程与 WorkflowHub 工作流 | **3,607** | 4.1% |
| 4 | `zenodo` | Zenodo 上带 DOI 的科研软件存档 | **1,962** | 2.2% |
| 5 | `huggingface` | 蛋白质、DNA、单细胞与病理模型及数据集 | **1,520** | 1.7% |
| 6 | `bioconductor` | Bioconductor 软件与工作流包（含下载评分），以及 CRAN 中组学、系统发育、流行病学、医学影像与生态学任务视图 | **1,371** | 1.6% |
| 7 | `sourceforge` | 经典生物信息发布（`Bowtie`、`BBMap`、`Subread`、`RDP Classifier`） | **1,063** | 1.2% |
| 8 | `gitlab` | GitLab.com、Codeberg 与研究机构代码平台：巴斯德研究所、EMBL、EBI、LCSB、INRAE ForgeMIA、Inria、亥姆霍兹联合会（`BUSCO`、`LAST`） | **200** | 0.2% |
| 9 | `journals` | 经 Europe PMC 收录的软件论文：Bioinformatics、BMC Bioinformatics、NAR、Genome Biology、PLOS Computational Biology、GigaScience 等（显示引用次数） | **121** | 0.1% |
| 10 | `julia-matlab` | Julia General 注册表（`BioJulia`、`Catalyst.jl`）与 MATLAB File Exchange 生物工具箱 | **31** | 0.0% |
| 11 | `academic-web` | 课题组与研究所独立网站（`BLAST+`、`Clustal Omega`、`MEGA`、`PLINK 1.9`、`MODELLER`、`ChimeraX`、`FSL`、`SPM`） | **23** | 0.0% |

<!-- /oci:sort-rows -->

---

## 15 大生物学科

每条记录带有 15 位学科位掩码（`domMask`）以及指向 81 个子方向的索引列表（`subIdxs`）。全库 87,468 条记录共有 **125,959** 次学科归属，平均每个工具 **1.440** 个学科；香农熵 $`H = 3.515\text{ bits}`$，达到 $`\log_2 15`$ 的 **90.0%**：

<!-- oci:sort-rows col=5 -->

| # | 学科 ID | 中英文范围 | 子方向 | 收录工具 | 代表性旗舰项目 |
|---:|---|---|---:|---:|---|
| 1 | `bioinfo-infrastructure` | 生物信息基础设施与工作流 · Bioinformatics Infrastructure & Workflows | 6 | **29,850** | `Nextflow`、`Snakemake`、`Galaxy`、`Biopython`、`pysam`、`IGV` |
| 2 | `general-education` | 通用生物、教学与资源导航 · General Biology, Education & Curated Lists | 4 | **15,510** | `Opentrons`、`PyLabRobot`、教程、awesome 清单 |
| 3 | `imaging-neuroscience` | 生物成像、医学影像与神经科学 · Bioimaging, Medical Imaging & Neuroscience | 6 | **13,968** | `napari`、`Fiji`、`Cellpose`、`MONAI`、`MNE-Python`、`DeepLabCut` |
| 4 | `genomics-sequence` | 基因组与序列分析 · Genomics & Sequence Analysis | 6 | **11,093** | `minimap2`、`BWA`、`samtools`、`GATK`、`DeepVariant`、`SPAdes`、`hifiasm` |
| 5 | `transcriptomics-regulation` | 转录组与基因调控 · Transcriptomics & Gene Regulation | 6 | **9,825** | `salmon`、`STAR`、`DESeq2`、`MACS`、`deepTools`、`ViennaRNA` |
| 6 | `biomedical-genetics` | 医学遗传、肿瘤与流行病学 · Biomedical Genetics, Cancer & Epidemiology | 6 | **8,777** | `Hail`、`REGENIE`、`PLINK 2`、`cBioPortal`、`EpiNow2`、`MiXCR` |
| 7 | `microbiome-metagenomics` | 微生物组、宏基因组与病毒学 · Microbiome, Metagenomics & Virology | 5 | **5,749** | `QIIME 2`、`DADA2`、`Kraken 2`、`MetaPhlAn`、`CheckM2`、`GTDB-Tk` |
| 8 | `single-cell-spatial` | 单细胞与空间组学 · Single-Cell & Spatial Omics | 6 | **5,312** | `Scanpy`、`Seurat`、`scvi-tools`、`Squidpy`、`scVelo`、`CellRank` |
| 9 | `proteomics-metabolomics` | 蛋白质组、代谢组与蛋白功能 · Proteomics, Metabolomics & Protein Function | 4 | **4,858** | `OpenMS`、`DIA-NN`、`FragPipe`、`MZmine`、`xcms`、`InterProScan` |
| 10 | `structural-biology` | 结构生物学与生物分子模拟 · Structural Biology & Biomolecular Simulation | 5 | **4,272** | `AlphaFold`、`ColabFold`、`RFdiffusion`、`ProteinMPNN`、`OpenMM`、`RELION` |
| 11 | `ecology-biodiversity` | 生态学与生物多样性 · Ecology & Biodiversity | 5 | **4,130** | `vegan`、`rgbif`、`biomod2`、`BirdNET`、`MegaDetector`、`ctmm` |
| 12 | `evolution-phylogenetics` | 进化、系统发育与群体遗传 · Evolution, Phylogenetics & Population Genetics | 5 | **3,575** | `IQ-TREE`、`RAxML-NG`、`BEAST 2`、`msprime`、`SLiM`、`Nextstrain` |
| 13 | `systems-synthetic-biology` | 系统生物学与合成生物学 · Systems & Synthetic Biology | 5 | **3,507** | `COBRApy`、`libSBML`、`Tellurium`、`COPASI`、`PhysiCell`、`DNA Chisel` |
| 14 | `ml-ai-biology` | 生物学中的机器学习与人工智能 · Machine Learning & AI for Biology | 5 | **3,006** | `ESM`、`ProtTrans`、`Evo`、`scGPT`、`BioBERT`、`ProteinGym` |
| 15 | `drug-discovery-cheminformatics` | 药物发现与化学信息学 · Drug Discovery & Cheminformatics | 7 | **2,527** | `RDKit`、`AutoDock Vina`、`DiffDock`、`REINVENT4`、`OpenFF`、`AiZynthFinder` |

<!-- /oci:sort-rows -->

---

## 数理模型与核心算法

> **完整方法论**：[**`docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md`**](docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md)（[English](docs/METHODOLOGY_AND_ARCHITECTURE.md)）推导了全部排序公式、同名陷阱守卫、去重规则与前端检索复杂度上界，并由 [`scripts/verify_methodology.py`](scripts/verify_methodology.py) 的 **21 项自动核验**支撑。

<div align="center">
<img src="docs/assets/analytics-math-panels.zh.svg" width="920" alt="GitHub 星标集中度（基尼系数 0.8523）、来源数量、影响力与活跃度得分。前 1% 的 GitHub 仓库占全部星标的 42.8%。">
</div>

### 1. 归一化综合质量评分（`compute_quality_and_flags`）

12 个平台的热度信号各不相同，统一映射到有界评分 $`Q(r) \in [1.0, 100.0]`$，由以下几项组成：

- 按平台校准的影响力 $`I_p`$
- 随时间指数衰减的维护活跃度 $`R(\Delta t)`$
- 工程规范度 $`H_{\mathrm{hyg}} \in [0, 20]`$
- 来源可信度 $`P_{\mathrm{prov}} \in [0, 13]`$
- 已归档仓库固定扣 `18` 分

```math
Q(r) = \operatorname{clip}_{[1,100]}\!\Bigl(I_p(s, d) + 22\,e^{-\Delta t/365} + H_{\mathrm{hyg}}(r) + \min\!\bigl(13, \tfrac{1}{10}S_{\mathrm{rel}}\bigr) - 18\,\mathbf{1}_{\mathrm{arch}}\Bigr).
```

GitHub 影响力在 $`s^{\star} = 10^{45/13.5} - 1 \approx 2{,}153.43`$ 星处饱和，$`I_{\mathrm{GH}}(s) = \min(45,\, 13.5\log_{10}(s+1))`$；活跃度每 $`t_{1/2} = 365\ln 2 \approx 253.00`$ 天减半。

### 2. 星标集中度（基尼系数 $`G`$）与小众宝藏识别

把全部 $`N = 61{,}499`$ 个 GitHub 生物仓库按星标排序，基尼系数显示出极强的偏斜：

```math
G = \frac{\sum_{i=1}^{N}(2i - N - 1)\,s_{(i)}}{N\sum_{i=1}^{N} s_{(i)}} = 0.8523 \qquad (\text{top }1\% = 42.8\%\text{ of stars},\;\; s < 60\text{ accounts for }89.0\%).
```

只按星标排序会埋没专业课题组代码。OpenBioIndex 用下面的规则找出 **40,223 个活跃小众宝藏**（占全库 `46.0%`）：

```math
\mathrm{IsNicheGem}(r) \iff \neg\mathrm{archived} \;\land\; s < 60 \;\land\; (\Delta t \le 365 \lor \mathrm{has\_release}) \;\land\; S_{\mathrm{rel}} \ge 35.
```

### 3. 通道重叠（捕获-再捕获）

每条记录带有 29 位来源掩码 $`\sigma_i`$：

- **68,358 条（`78.2%`）** 只被一个通道发现（$`\operatorname{popcount}(\sigma_i)=1`$）。
- **19,110 条（`21.8%`）** 被 2 至 12 个独立通道交叉确认：2 个通道 `13,188` 条、3 个通道 `3,849` 条、4 个及以上 `2,073` 条。

---

## 系统架构与每周自动同步

<div align="center">
<img src="docs/assets/architecture-pipeline.zh.svg" width="920" alt="每周数据流：12 个平台的数据经去重、分类与校验，生成目录、元数据、中文简介与更新日志。">
</div>

| 路径 | 作用与内容 |
|---|---|
| [`scripts/taxonomy.py`](scripts/taxonomy.py) | 15 大学科、81 个子方向、12 个平台、29 条来源、同名陷阱守卫、可信生物组织与质量评分 |
| [`scripts/crawl_github_bio.py`](scripts/crawl_github_bio.py) | GitHub 爬虫：按创建日期分片的话题检索、README 查询、组织、awesome 清单、JOSS、arXiv q-bio 与 bioRxiv 代码链接、crates/npm，以及外部爬虫发现的链接 |
| [`scripts/crawl_science_ai.py`](scripts/crawl_science_ai.py) · [`crawl_forges_pkgs.py`](scripts/crawl_forges_pkgs.py) · [`crawl_ecosystems_ext.py`](scripts/crawl_ecosystems_ext.py) | bio.tools、Bioconductor、CRAN、Galaxy ToolShed、nf-core、WorkflowHub、RSD、Zenodo、Hugging Face、Europe PMC；GitLab、Codeberg、研究机构代码平台、SourceForge；Bioconda、PyPI、Spack、Debian Med、Julia 与 MATLAB |
| [`scripts/merge_all_platforms.py`](scripts/merge_all_platforms.py) · [`normalizers.py`](scripts/normalizers.py) | 跨平台仓库名/DOI/主页去重，SPDX/语言/URL 规范化，生成 21 列 JSON |
| [`scripts/verify_catalog.py`](scripts/verify_catalog.py) · [`verify_methodology.py`](scripts/verify_methodology.py) | 结构、规范度与基准门禁，以及 21 项数学、守恒与实证核验 |
| [`scripts/gen_visuals.py`](scripts/gen_visuals.py) · [`render_docs.py`](scripts/render_docs.py) · [`check_math.mjs`](scripts/check_math.mjs) | 确定性中英文 SVG 图（`docs/assets/`）、从模板渲染 README、MathJax 与链接检查 |
| [`data/`](data/) · [`public/data/`](public/data/) | 451 个 GitHub 种子、30 个非 GitHub 种子、628 个严格话题、`repos.json`（`23.77 MB`）、`meta.json`、`desc_zh.json`（`715` 条人工中文简介） |
| [`src/`](src/) | React 19 + TypeScript + Tailwind v4 网页图谱（洞察视图、洛伦兹曲线与许可证分析、结构化与中英同义词检索）；WebGL2 玻璃控件来自 [Liquid Glass UI](https://github.com/bilalgursen/liquid-glass)（MIT，见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)） |
| [`.github/workflows/`](.github/workflows/) | [`ci.yml`](.github/workflows/ci.yml)（Python、MathJax、SVG 与 Vite 校验）和 [`weekly-sync.yml`](.github/workflows/weekly-sync.yml)（每周一 `03:00 UTC` 同步并部署 Pages） |

---

## 快速开始与编程调用

### 本地运行网页图谱

```bash
git clone https://github.com/FelixJiashengFu/open-bio-index.git
cd open-bio-index
npm ci
npm run dev      # 本地 Vite 开发服务器
npm run build    # 生产构建 -> dist/
```

### 单文件离线版

安装依赖后运行 `npm run offline`，双击 `.cache/open-bio-index-offline.html` 即可断网检索。这份快照内嵌完整目录和界面。访问外部项目需要网络，离线版隐藏了分享链接按钮。浏览器可能限制本地文件保存收藏。

每周同步会从目录中选取前 200 条未归档记录供网页预览。首页加载完整目录时只展示少量预览，带查询条件的链接跳过预览。运行 `npm test` 验证构建、加载、搜索与本地收藏，运行 `python scripts/check_collections.py --strict` 核对专题中的所有项目。

### 完整多平台爬取（需 `gh auth login` 或 `GITHUB_TOKEN`）

```bash
python3 -u scripts/crawl_science_ai.py --mode full        # bio.tools、Bioconductor、Galaxy、nf-core、Europe PMC ...
python3 -u scripts/crawl_forges_pkgs.py --mode full       # GitLab、Codeberg、研究机构代码平台、SourceForge
python3 -u scripts/crawl_ecosystems_ext.py --mode full    # Bioconda、PyPI、Spack、Debian Med、Julia、MATLAB
python3 -u scripts/crawl_github_bio.py --mode full        # GitHub 各通道 + 外部链接
python3 -u scripts/merge_all_platforms.py --mode full --reclassify
python3 scripts/verify_catalog.py && python3 scripts/verify_methodology.py
python3 scripts/gen_visuals.py && python3 scripts/render_docs.py
```

可选环境变量：Europe PMC、bio.tools 与 Bioconductor 无需密钥；`ZENODO_TOKEN` 提高 Zenodo 每页条数；`CRAWLER_USER_AGENT` 覆盖默认的通用爬虫 UA。

### 用 Python 直接读取 `public/data/repos.json`

```python
import json

meta = json.load(open("public/data/meta.json", encoding="utf-8"))
raw = json.load(open("public/data/repos.json", encoding="utf-8"))
fields = raw["fields"]  # 21 个紧凑列

sc_bit = 1 << next(i for i, d in enumerate(meta["domains"]) if d["id"] == "single-cell-spatial")
sc_tools = sorted(
    (dict(zip(fields, row)) for row in raw["rows"] if row[10] & sc_bit),
    key=lambda r: -r["quality"],
)
print(f"单细胞/空间组学工具 {len(sc_tools)} 个；第一名：{sc_tools[0]['fullName']}（Q={sc_tools[0]['quality']}）")
```

---

## 自动化校验、CI 与开源协议

```bash
# 1. Python 分类、陷阱守卫、连接器、去重与种子单元测试
python3 -m unittest discover -s scripts/tests -v

# 2. 目录完整性与跨平台基准门禁
python3 scripts/verify_catalog.py

# 3. 21 项数学、守恒、基尼系数与种子召回核验
python3 scripts/verify_methodology.py

# 3b. 本 README 中的所有数字都由 docs/templates/*.tpl + public/data 渲染
python3 scripts/render_docs.py --check

# 4. 确定性 SVG 生成与 MathJax/链接检查
python3 scripts/gen_visuals.py
(cd scripts && npm ci) && node scripts/check_math.mjs README.md README.zh-CN.md docs/METHODOLOGY_AND_ARCHITECTURE.md docs/METHODOLOGY_AND_ARCHITECTURE.zh-CN.md

# 5. TypeScript 构建与前端检索延迟基准（单次查询 < 60 ms）
npm run build && node scripts/verify_frontend.mjs
```

* **开源协议**：[MIT License](LICENSE)。目录条目链接到各上游项目，上游项目保留各自的许可证。
* **作者**：**Fe**（[@FelixJiashengFu](https://github.com/FelixJiashengFu)）· 姊妹项目 [OpenChemIndex](https://github.com/FelixJiashengFu/open-chem-index) · [OpenPhysIndex](https://github.com/FelixJiashengFu/open-phys-index)。
