"""
OpenBioIndex 15-Domain Biology Taxonomy, Disambiguator & Quality Scorer.

Classifies open-source biology, bioinformatics and computational-biology software across
15 biology domains and 81 subfields, while filtering out the many products that merely
borrow biology words: the Biome linter, the macOS Darwin kernel, GitKraken and the Kraken
exchange, GNOME Evolution and Evolution API, antivirus and malware "virus" tools, mutation
testing, genetic and evolutionary optimisation algorithms, Conway's Game of Life, "cell"
in spreadsheets and phones, fitness and diet apps, hospital-management systems and
COVID tracker dashboards, plus generic computer-vision repos that only touch a medical dataset.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any

# ---------------------------------------------------------------------------
# 15 Primary Biology Domains + 81 Subfields
# ---------------------------------------------------------------------------

DOMAINS: list[dict[str, Any]] = [
    {
        "id": "genomics-sequence",
        "name_zh": "基因组学与序列分析",
        "name_en": "Genomics & Sequence Analysis",
        "desc_zh": "读段比对、变异检测、基因组组装、注释与比较基因组、长读长测序和序列相似性搜索。",
        "desc_en": "Read alignment, variant calling, genome assembly, annotation & comparative genomics, long reads, and homology search.",
        "icon": "Dna",
        "subcategories": [
            {"id": "read-alignment", "name_zh": "读段比对与预处理", "name_en": "Read Alignment & QC"},
            {"id": "variant-calling", "name_zh": "变异检测与基因分型", "name_en": "Variant Calling & Genotyping"},
            {"id": "genome-assembly", "name_zh": "基因组组装与校正", "name_en": "Genome Assembly & Polishing"},
            {"id": "annotation-comparative", "name_zh": "基因组注释与比较基因组", "name_en": "Annotation & Comparative Genomics"},
            {"id": "long-read-sequencing", "name_zh": "长读长与纳米孔测序", "name_en": "Long-Read & Nanopore Sequencing"},
            {"id": "sequence-search", "name_zh": "序列比对与同源搜索", "name_en": "Sequence Alignment & Homology Search"},
        ],
    },
    {
        "id": "transcriptomics-regulation",
        "name_zh": "转录组与表观调控",
        "name_en": "Transcriptomics & Gene Regulation",
        "desc_zh": "RNA-seq 定量、差异表达、可变剪接、ChIP/ATAC/甲基化表观组、调控网络与非编码 RNA。",
        "desc_en": "RNA-seq quantification, differential expression, splicing, ChIP/ATAC/methylation epigenomics, regulatory networks, and ncRNA.",
        "icon": "Activity",
        "subcategories": [
            {"id": "rnaseq-quantification", "name_zh": "RNA-seq 定量与比对", "name_en": "RNA-seq Quantification"},
            {"id": "differential-expression", "name_zh": "差异表达与富集分析", "name_en": "Differential Expression & Enrichment"},
            {"id": "splicing-isoforms", "name_zh": "可变剪接与转录本异构体", "name_en": "Splicing & Isoforms"},
            {"id": "epigenomics", "name_zh": "表观组 (ChIP/ATAC/甲基化/Hi-C)", "name_en": "Epigenomics (ChIP/ATAC/Methylation/Hi-C)"},
            {"id": "regulatory-networks", "name_zh": "转录调控、基序与基因网络", "name_en": "Regulatory Motifs & Gene Networks"},
            {"id": "noncoding-rna", "name_zh": "非编码 RNA 与 RNA 结构", "name_en": "Non-coding RNA & RNA Structure"},
        ],
    },
    {
        "id": "single-cell-spatial",
        "name_zh": "单细胞与空间组学",
        "name_en": "Single-Cell & Spatial Omics",
        "desc_zh": "单细胞 RNA-seq 分析、数据整合与细胞注释、单细胞多组学、空间转录组、轨迹与 RNA 速率、流式细胞术。",
        "desc_en": "scRNA-seq analysis, integration & cell annotation, single-cell multi-omics, spatial transcriptomics, trajectories, and cytometry.",
        "icon": "Grid",
        "subcategories": [
            {"id": "scrna-analysis", "name_zh": "单细胞 RNA-seq 分析框架", "name_en": "scRNA-seq Analysis Frameworks"},
            {"id": "sc-integration-annotation", "name_zh": "批次整合与细胞类型注释", "name_en": "Integration & Cell-Type Annotation"},
            {"id": "sc-multiomics", "name_zh": "单细胞多组学 (ATAC/CITE/克隆)", "name_en": "Single-Cell Multi-omics"},
            {"id": "spatial-omics", "name_zh": "空间转录组与空间组学", "name_en": "Spatial Transcriptomics & Omics"},
            {"id": "trajectory-velocity", "name_zh": "发育轨迹与 RNA 速率", "name_en": "Trajectories & RNA Velocity"},
            {"id": "cytometry", "name_zh": "流式与质谱细胞术", "name_en": "Flow & Mass Cytometry"},
        ],
    },
    {
        "id": "proteomics-metabolomics",
        "name_zh": "蛋白质组与代谢组",
        "name_en": "Proteomics & Metabolomics",
        "desc_zh": "质谱蛋白质组、翻译后修饰、代谢组与脂质组、蛋白功能注释与蛋白互作组。",
        "desc_en": "Mass-spec proteomics and PTMs, metabolomics & lipidomics, protein function annotation, and protein interactomes.",
        "icon": "FlaskConical",
        "subcategories": [
            {"id": "ms-proteomics", "name_zh": "质谱蛋白质组与 PTM", "name_en": "MS Proteomics & PTMs"},
            {"id": "metabolomics-lipidomics", "name_zh": "代谢组与脂质组", "name_en": "Metabolomics & Lipidomics"},
            {"id": "protein-function", "name_zh": "蛋白功能、结构域与 GO 注释", "name_en": "Protein Function & Domain Annotation"},
            {"id": "interactomics", "name_zh": "蛋白互作与相互作用组", "name_en": "Protein Interactions & Interactomes"},
        ],
    },
    {
        "id": "structural-biology",
        "name_zh": "结构生物学",
        "name_en": "Structural Biology",
        "desc_zh": "蛋白结构预测、蛋白设计、冷冻电镜与晶体学、生物分子模拟与对接、结构可视化与分析。",
        "desc_en": "Protein structure prediction, protein design, cryo-EM & crystallography, biomolecular simulation & docking, and structure viz.",
        "icon": "Box",
        "subcategories": [
            {"id": "structure-prediction", "name_zh": "蛋白结构预测 (AlphaFold 类)", "name_en": "Structure Prediction"},
            {"id": "protein-design", "name_zh": "蛋白设计与工程", "name_en": "Protein Design & Engineering"},
            {"id": "cryoem-crystallography", "name_zh": "冷冻电镜、晶体学与 NMR 结构", "name_en": "Cryo-EM, Crystallography & NMR"},
            {"id": "biomolecular-simulation", "name_zh": "生物分子模拟与分子对接", "name_en": "Biomolecular Simulation & Docking"},
            {"id": "structure-analysis-viz", "name_zh": "结构分析与分子可视化", "name_en": "Structure Analysis & Visualization"},
        ],
    },
    {
        "id": "evolution-phylogenetics",
        "name_zh": "进化与系统发育",
        "name_en": "Evolution & Phylogenetics",
        "desc_zh": "系统发育树推断、群体遗传学、分子进化与选择分析、系统动力学与祖先重建。",
        "desc_en": "Phylogenetic inference, population genetics, molecular evolution & selection, phylodynamics, and ancestral reconstruction.",
        "icon": "GitBranch",
        "subcategories": [
            {"id": "phylogenetic-inference", "name_zh": "系统发育树推断", "name_en": "Phylogenetic Inference"},
            {"id": "population-genetics", "name_zh": "群体遗传学与溯祖模拟", "name_en": "Population Genetics & Coalescent"},
            {"id": "molecular-evolution", "name_zh": "分子进化与选择检测", "name_en": "Molecular Evolution & Selection"},
            {"id": "phylodynamics", "name_zh": "系统动力学与病原体进化", "name_en": "Phylodynamics & Pathogen Evolution"},
            {"id": "tree-visualization", "name_zh": "进化树可视化与操作", "name_en": "Tree Visualization & Manipulation"},
        ],
    },
    {
        "id": "microbiome-metagenomics",
        "name_zh": "微生物组与宏基因组",
        "name_en": "Microbiome & Metagenomics",
        "desc_zh": "16S 扩增子、宏基因组分类与功能谱、分箱与 MAG、微生物基因组与耐药基因、病毒组学。",
        "desc_en": "16S amplicons, metagenomic profiling, binning & MAGs, microbial genomics & AMR, and virology.",
        "icon": "Bug",
        "subcategories": [
            {"id": "amplicon-16s", "name_zh": "16S/ITS 扩增子分析", "name_en": "Amplicon (16S/ITS) Analysis"},
            {"id": "metagenomic-profiling", "name_zh": "宏基因组分类与功能谱", "name_en": "Metagenomic Profiling"},
            {"id": "binning-mags", "name_zh": "宏基因组组装、分箱与 MAG", "name_en": "Assembly, Binning & MAGs"},
            {"id": "microbial-genomics-amr", "name_zh": "微生物基因组与耐药基因", "name_en": "Microbial Genomics & AMR"},
            {"id": "virology", "name_zh": "病毒组学与病毒基因组", "name_en": "Virology & Viromics"},
        ],
    },
    {
        "id": "ecology-biodiversity",
        "name_zh": "生态学与生物多样性",
        "name_en": "Ecology & Biodiversity",
        "desc_zh": "物种出现记录与分类学、物种分布模型、生物声学与相机陷阱、种群群落生态、动物运动与生物遥测。",
        "desc_en": "Occurrence data & taxonomy, species distribution models, bioacoustics & camera traps, population/community ecology, and movement.",
        "icon": "Leaf",
        "subcategories": [
            {"id": "biodiversity-taxonomy", "name_zh": "生物多样性数据与分类学", "name_en": "Biodiversity Data & Taxonomy"},
            {"id": "species-distribution", "name_zh": "物种分布与生态位模型", "name_en": "Species Distribution Models"},
            {"id": "bioacoustics-cameratraps", "name_zh": "生物声学与相机陷阱识别", "name_en": "Bioacoustics & Camera Traps"},
            {"id": "population-community-ecology", "name_zh": "种群与群落生态模型", "name_en": "Population & Community Ecology"},
            {"id": "movement-telemetry", "name_zh": "动物运动与生物遥测", "name_en": "Animal Movement & Telemetry"},
        ],
    },
    {
        "id": "systems-synthetic-biology",
        "name_zh": "系统与合成生物学",
        "name_en": "Systems & Synthetic Biology",
        "desc_zh": "SBML 动力学建模、约束代谢模型 (FBA/COBRA)、通路与网络分析、合成生物学设计、多细胞与基于主体的模拟。",
        "desc_en": "SBML kinetic modelling, constraint-based metabolism (FBA/COBRA), pathway & network analysis, synthetic biology design, multicellular ABMs.",
        "icon": "Network",
        "subcategories": [
            {"id": "kinetic-modeling-sbml", "name_zh": "动力学建模与 SBML", "name_en": "Kinetic Modelling & SBML"},
            {"id": "metabolic-models-fba", "name_zh": "约束代谢模型 (FBA/COBRA)", "name_en": "Constraint-Based Metabolic Models"},
            {"id": "pathway-network-analysis", "name_zh": "通路与生物网络分析", "name_en": "Pathway & Network Analysis"},
            {"id": "synthetic-biology", "name_zh": "合成生物学与基因线路设计", "name_en": "Synthetic Biology & Genetic Circuits"},
            {"id": "multicellular-abm", "name_zh": "多细胞与基于主体的模拟", "name_en": "Multicellular & Agent-Based Simulation"},
        ],
    },
    {
        "id": "biomedical-genetics",
        "name_zh": "生物医学与遗传学",
        "name_en": "Biomedical Genetics & Health",
        "desc_zh": "GWAS 与统计遗传学、临床变异解读、肿瘤基因组、传染病流行病学、免疫信息学与药物基因组学。",
        "desc_en": "GWAS & statistical genetics, clinical variant interpretation, cancer genomics, infectious-disease epidemiology, immunoinformatics, pharmacogenomics.",
        "icon": "HeartPulse",
        "subcategories": [
            {"id": "gwas-statistical-genetics", "name_zh": "GWAS 与统计遗传学", "name_en": "GWAS & Statistical Genetics"},
            {"id": "clinical-variants", "name_zh": "临床变异注释与解读", "name_en": "Clinical Variant Interpretation"},
            {"id": "cancer-genomics", "name_zh": "肿瘤基因组学", "name_en": "Cancer Genomics"},
            {"id": "epidemiology", "name_zh": "传染病流行病学建模", "name_en": "Infectious-Disease Epidemiology"},
            {"id": "immunoinformatics", "name_zh": "免疫信息学 (TCR/BCR/HLA)", "name_en": "Immunoinformatics (TCR/BCR/HLA)"},
            {"id": "pharmacogenomics-drug", "name_zh": "药物基因组与药物-靶标", "name_en": "Pharmacogenomics & Drug-Target"},
        ],
    },
    {
        "id": "imaging-neuroscience",
        "name_zh": "生物影像与神经科学",
        "name_en": "Bioimaging & Neuroscience",
        "desc_zh": "显微图像分割与分析、医学影像、神经影像 (MRI/fMRI)、电生理与锋电位分选、计算神经模型、行为与姿态追踪。",
        "desc_en": "Microscopy segmentation, medical imaging, neuroimaging (MRI/fMRI), electrophysiology & spike sorting, neural models, behaviour tracking.",
        "icon": "Microscope",
        "subcategories": [
            {"id": "bioimage-analysis", "name_zh": "显微图像分析与细胞分割", "name_en": "Bioimage Analysis & Segmentation"},
            {"id": "medical-imaging", "name_zh": "医学影像分析", "name_en": "Medical Imaging"},
            {"id": "neuroimaging", "name_zh": "神经影像 (MRI/fMRI/EEG)", "name_en": "Neuroimaging (MRI/fMRI/EEG)"},
            {"id": "electrophysiology", "name_zh": "电生理与锋电位分选", "name_en": "Electrophysiology & Spike Sorting"},
            {"id": "computational-neuroscience", "name_zh": "计算神经科学模型", "name_en": "Computational Neuroscience Models"},
            {"id": "behavior-pose", "name_zh": "动物行为与姿态追踪", "name_en": "Behaviour & Pose Tracking"},
        ],
    },
    {
        "id": "ml-ai-biology",
        "name_zh": "生物 AI 与机器学习",
        "name_en": "AI & Machine Learning for Biology",
        "desc_zh": "蛋白语言模型、基因组深度学习、生物基础模型、生物医学文本挖掘与生物 ML 基准数据集。",
        "desc_en": "Protein language models, genomic deep learning, biology foundation models, biomedical NLP, and bio-ML benchmarks.",
        "icon": "Sparkles",
        "subcategories": [
            {"id": "protein-language-models", "name_zh": "蛋白语言模型", "name_en": "Protein Language Models"},
            {"id": "genomic-deep-learning", "name_zh": "基因组与调控深度学习", "name_en": "Genomic Deep Learning"},
            {"id": "bio-foundation-models", "name_zh": "生物基础模型与单细胞大模型", "name_en": "Biology Foundation Models"},
            {"id": "biomedical-nlp", "name_zh": "生物医学文本挖掘与大模型", "name_en": "Biomedical NLP & LLMs"},
            {"id": "bio-ml-benchmarks", "name_zh": "生物 ML 基准与数据集", "name_en": "Bio-ML Benchmarks & Datasets"},
        ],
    },
    {
        "id": "bioinfo-infrastructure",
        "name_zh": "生物信息基础设施",
        "name_en": "Bioinformatics Infrastructure",
        "desc_zh": "工作流引擎 (Nextflow/Snakemake/Galaxy/CWL)、生物文件格式与 I/O、数据库与 API 客户端、基因组浏览器、通用生物信息库与容器。",
        "desc_en": "Workflow engines (Nextflow/Snakemake/Galaxy/CWL), file formats & I/O, database/API clients, genome browsers, core libraries and containers.",
        "icon": "Workflow",
        "subcategories": [
            {"id": "workflow-managers", "name_zh": "工作流引擎与分析流程", "name_en": "Workflow Managers & Pipelines"},
            {"id": "formats-io", "name_zh": "生物文件格式与高效 I/O", "name_en": "File Formats & I/O"},
            {"id": "databases-apis", "name_zh": "生物数据库与 API 客户端", "name_en": "Databases & API Clients"},
            {"id": "genome-browsers-viz", "name_zh": "基因组浏览器与组学可视化", "name_en": "Genome Browsers & Omics Viz"},
            {"id": "core-libraries", "name_zh": "通用生物信息库 (Biopython 等)", "name_en": "Core Libraries (Biopython & co.)"},
            {"id": "containers-hpc", "name_zh": "容器、云与 HPC 部署", "name_en": "Containers, Cloud & HPC"},
        ],
    },
    {
        "id": "general-education",
        "name_zh": "综合、教育与实验室工具",
        "name_en": "General, Education & Lab Tools",
        "desc_zh": "生物信息教程与课程、Awesome 资源列表、实验室信息管理 (LIMS/ELN) 与实验自动化，以及通用计算生物学工具。",
        "desc_en": "Bioinformatics tutorials & courses, awesome lists, lab informatics (LIMS/ELN) & lab automation, and general computational biology.",
        "icon": "BookOpen",
        "subcategories": [
            {"id": "education-tutorials", "name_zh": "教程、课程与教材", "name_en": "Tutorials, Courses & Books"},
            {"id": "awesome-directories", "name_zh": "Awesome 列表与资源目录", "name_en": "Awesome Lists & Directories"},
            {"id": "lab-informatics-automation", "name_zh": "实验室信息管理与自动化", "name_en": "Lab Informatics & Automation"},
            {"id": "general-computational", "name_zh": "通用计算生物学工具", "name_en": "General Computational Biology"},
        ],
    },
    {
        "id": "drug-discovery-cheminformatics",
        "name_zh": "药物发现与化学信息学",
        "name_en": "Drug Discovery & Cheminformatics",
        "desc_zh": "面向小分子与生物大分子的药物发现基础设施：化学信息学工具包与分子表示、分子对接与虚拟筛选、AI 药物设计与分子生成、ADMET/QSAR 与毒性预测、化学数据库与检索、逆合成与反应预测，以及力场与自由能计算。",
        "desc_en": "Small-molecule and biomolecular drug-discovery infrastructure: cheminformatics toolkits and molecular representations, docking and virtual screening, AI drug design and molecular generation, ADMET/QSAR and toxicity prediction, chemical databases and search, retrosynthesis and reaction prediction, and force fields and free-energy calculations.",
        "icon": "Pill",
        "subcategories": [
            {"id": "cheminformatics-toolkits", "name_zh": "化学信息学工具包与分子表示", "name_en": "Cheminformatics Toolkits & Representations"},
            {"id": "molecular-docking-screening", "name_zh": "分子对接与虚拟筛选", "name_en": "Molecular Docking & Virtual Screening"},
            {"id": "ai-drug-discovery", "name_zh": "AI 药物发现与分子生成", "name_en": "AI Drug Discovery & Molecular Generation"},
            {"id": "admet-qsar-toxicology", "name_zh": "ADMET、QSAR 与毒性预测", "name_en": "ADMET, QSAR & Toxicity Prediction"},
            {"id": "chemical-databases-identification", "name_zh": "化学数据库、检索与标识", "name_en": "Chemical Databases, Search & Identifiers"},
            {"id": "retrosynthesis-reactions", "name_zh": "逆合成与反应预测", "name_en": "Retrosynthesis & Reaction Prediction"},
            {"id": "molecular-simulation-forcefields", "name_zh": "分子模拟、力场与自由能", "name_en": "Molecular Simulation, Force Fields & Free Energy"},
        ],
    },
]

DOMAIN_INDEX = {d["id"]: i for i, d in enumerate(DOMAINS)}
SUBCATEGORY_LIST: list[dict[str, str]] = []
SUBCATEGORY_INDEX: dict[str, int] = {}
for _dom in DOMAINS:
    for _sub in _dom["subcategories"]:
        SUBCATEGORY_INDEX[_sub["id"]] = len(SUBCATEGORY_LIST)
        SUBCATEGORY_LIST.append({**_sub, "domain_id": _dom["id"]})

GENERIC_SUBCATEGORIES = {"general-computational"}
FALLBACK_DOMAIN = "general-education"
FALLBACK_SUBCATEGORY = "general-computational"

# ---------------------------------------------------------------------------
# 12 Platforms & 29 Discovery Sources (29-bit safe for JS bitwise ops)
# ---------------------------------------------------------------------------

PLATFORMS: list[dict[str, str]] = [
    {"id": "github", "name_zh": "GitHub", "name_en": "GitHub"},
    {"id": "gitlab", "name_zh": "GitLab / Codeberg（含科研机构）", "name_en": "GitLab, Codeberg & Institutional Forges"},
    {"id": "bioconductor", "name_zh": "Bioconductor / CRAN", "name_en": "Bioconductor & CRAN"},
    {"id": "conda-pypi", "name_zh": "Bioconda / PyPI / Debian Med / Spack", "name_en": "Bioconda, PyPI, Debian Med & Spack"},
    {"id": "biotools", "name_zh": "bio.tools 注册表与 RSD", "name_en": "bio.tools Registry & RSDs"},
    {"id": "workflows", "name_zh": "Galaxy / nf-core / WorkflowHub 工作流", "name_en": "Galaxy, nf-core & WorkflowHub"},
    {"id": "julia-matlab", "name_zh": "Julia / MATLAB 生态", "name_en": "Julia & MATLAB"},
    {"id": "zenodo", "name_zh": "Zenodo / Figshare 归档", "name_en": "Zenodo & Figshare"},
    {"id": "huggingface", "name_zh": "Hugging Face 模型/数据集", "name_en": "Hugging Face Hub"},
    {"id": "journals", "name_zh": "同行评议软件论文 (Europe PMC)", "name_en": "Peer-Reviewed Software Papers (Europe PMC)"},
    {"id": "sourceforge", "name_zh": "SourceForge 经典软件", "name_en": "SourceForge"},
    {"id": "academic-web", "name_zh": "学术官网与独立软件", "name_en": "Academic & Standalone"},
]

PLATFORM_INDEX: dict[str, int] = {p["id"]: i for i, p in enumerate(PLATFORMS)}

PLATFORM_ALIASES: dict[str, str] = {
    "codeberg": "gitlab",
    "bitbucket": "gitlab",
    "gitlab-inst": "gitlab",
    "hf": "huggingface",
    "figshare": "zenodo",
    "bioc": "bioconductor",
    "cran": "bioconductor",
    "cran-bioc": "bioconductor",
    "conda": "conda-pypi",
    "conda-forge": "conda-pypi",
    "bioconda": "conda-pypi",
    "pypi": "conda-pypi",
    "spack": "conda-pypi",
    "debian": "conda-pypi",
    "debian-med": "conda-pypi",
    "crates": "conda-pypi",
    "npm": "conda-pypi",
    "biotools-rsd": "biotools",
    "rsd": "biotools",
    "galaxy": "workflows",
    "nf-core": "workflows",
    "nfcore": "workflows",
    "workflowhub": "workflows",
    "europepmc": "journals",
    "openalex": "journals",
    "journal": "journals",
    "julia": "julia-matlab",
    "matlab": "julia-matlab",
    "academic": "academic-web",
    "standalone": "academic-web",
}

SOURCES: list[str] = [
    "topic", "readme", "org", "awesome", "joss", "crates", "npm", "seed", "arxiv", "biorxiv",
    "gitlab", "bioconductor", "cran", "bioconda", "pypi", "debian", "spack",
    "biotools", "rsd", "galaxy", "nfcore", "workflowhub", "julia", "matlab",
    "zenodo", "huggingface", "europepmc", "sourceforge", "academic",
]

SOURCE_BIT: dict[str, int] = {s: (1 << i) for i, s in enumerate(SOURCES)}

SOURCE_ALIASES: dict[str, str] = {
    "codeberg": "gitlab",
    "bitbucket": "gitlab",
    "conda": "bioconda",
    "conda-forge": "bioconda",
    "ecosystems": "pypi",
    "bioc": "bioconductor",
    "debian-med": "debian",
    "helmholtz": "rsd",
    "nf-core": "nfcore",
    "figshare": "zenodo",
    "juliahub": "julia",
    "biojulia": "julia",
    "hf": "huggingface",
    "openalex": "europepmc",
    "pubmed": "europepmc",
    "medrxiv": "biorxiv",
    "non_github_seed": "seed",
    "curated": "seed",
}


def normalize_platform(platform: str | None) -> str:
    p = (platform or "github").strip().lower()
    if p in PLATFORM_INDEX:
        return p
    return PLATFORM_ALIASES.get(p, "academic-web")


def normalize_source(source: str | None) -> str | None:
    if not source:
        return None
    base = source.strip().lower().split(":")[0]
    if base in SOURCE_BIT:
        return base
    return SOURCE_ALIASES.get(base)


# ---------------------------------------------------------------------------
# Strict Topics vs Ambiguous Topics & False-Positive Traps
# ---------------------------------------------------------------------------

STRICT_BIO_TOPICS = {
    "protein", "genome", "genomes", "dna", "rna",
    # General
    "bioinformatics", "computational-biology", "biology", "systems-biology", "synthetic-biology",
    "molecular-biology", "cell-biology", "developmental-biology", "biostatistics", "biomedical",
    "biomedicine", "biomedical-informatics", "bioinformatics-pipeline", "bioinformatics-tool",
    "bioinformatics-tools", "bioinformatics-workflow", "bioinformatics-analysis", "bioinformatics-scripts",
    "computational-genomics", "life-sciences", "life-science", "biotech", "biotechnology", "bioengineering",
    "biocomputing", "mathematical-biology", "theoretical-biology", "quantitative-biology",
    # Genomics & sequencing
    "genomics", "genome-analysis", "genome-assembly", "de-novo-assembly",
    "genome-annotation", "gene-annotation", "comparative-genomics", "pangenome", "pangenomics",
    "ngs", "next-generation-sequencing", "high-throughput-sequencing", "sequencing", "dna-sequencing",
    "whole-genome-sequencing", "exome", "exome-sequencing", "targeted-sequencing",
    "variant-calling", "variant-caller", "snp", "snps", "snv", "indel", "structural-variants",
    "structural-variation", "copy-number", "cnv", "fastq", "fasta",     "gff", "gff3", "gtf", "htslib", "samtools", "bcftools", "bedtools", "bwa", "minimap2", "gatk",
    "read-alignment", "short-read", "long-read", "long-reads", "nanopore", "oxford-nanopore", "pacbio",
    "basecalling", "sequence-alignment", "multiple-sequence-alignment", "blast",
    "hmmer", "kmer", "k-mer", "kmers", "dna-sequence", "biological-sequences",
    "sequence-analysis", "telomere-to-telomere", "crispr", "crispr-cas9", "genome-editing",
    "gene-editing", "primer-design", "plasmid",
    # Transcriptomics & regulation
    "transcriptomics", "transcriptome", "rna-seq", "rnaseq", "bulk-rna-seq", "gene-expression",
    "differential-expression", "differential-gene-expression", "deseq2", "edger", "limma",
    "gene-set-enrichment", "gsea", "enrichment-analysis", "gene-ontology", "splicing",
    "alternative-splicing", "isoforms", "epigenomics", "epigenetics", "chip-seq", "chipseq", "atac-seq",
    "atacseq", "dna-methylation", "methylation", "bisulfite-sequencing", "hi-c", "hic", "chromatin",
    "3d-genome", "enhancers", "transcription-factors", "motif-discovery", "gene-regulatory-network",
    "gene-regulatory-networks", "mirna", "microrna", "lncrna", "ncrna", "rna-structure",
    "rna-folding", "rna-secondary-structure", "ribosome-profiling", "eqtl",
    # Single cell & spatial
    "single-cell", "singlecell", "single-cell-rna-seq", "scrna-seq", "scrnaseq", "single-cell-genomics",
    "single-cell-analysis", "single-cell-omics", "single-cell-multiomics", "scatac-seq", "cite-seq",
    "scanpy", "seurat", "anndata", "spatial-transcriptomics", "spatial-omics", "spatial-genomics",
    "visium", "merfish", "xenium", "cell-type-annotation", "cell-annotation", "batch-correction",
    "trajectory-inference", "pseudotime", "rna-velocity", "cell-atlas",
    "human-cell-atlas", "flow-cytometry", "cytometry", "mass-cytometry", "cytof",
    # Proteomics & metabolomics
    "proteomics", "proteome", "mass-spectrometry", "ms-proteomics", "peptide-identification",
    "label-free-quantification", "tmt", "data-independent-acquisition", "phosphoproteomics",
    "post-translational-modifications", "metabolomics", "metabolome", "lipidomics",
    "untargeted-metabolomics", "protein-function", "protein-function-prediction", "protein-annotation",
    "protein-domains", "protein-protein-interaction", "protein-protein-interactions",     "interactome", "glycomics", "glycoproteomics",
    # Structural biology
    "structural-biology", "protein-structure", "protein-structure-prediction", "protein-folding",
    "alphafold", "alphafold2", "alphafold3", "protein-design", "protein-engineering",
    "de-novo-protein-design", "antibody-design", "antibodies", "antibody", "enzyme-design",
    "cryo-em", "cryoem", "cryo-electron-microscopy", "cryo-et", "crystallography",
    "x-ray-crystallography", "protein-crystallography", "protein-data-bank", "biomolecules",
    "biomolecular-simulation", "biomolecular", "protein-ligand", "protein-ligand-docking",
    "molecular-docking", "protein-dynamics", "membrane-proteins", "pymol", "chimerax", "molecular-graphics",
    "proteins", "peptides", "peptide",
    # Evolution & phylogenetics
    "phylogenetics", "phylogenomics", "phylogeny", "phylogenetic-trees", "phylogenetic-tree",
    "phylogenetic-analysis", "evolutionary-biology", "molecular-evolution",
    "population-genetics", "population-genomics", "coalescent", "ancestral-reconstruction",
    "phylodynamics", "beast2", "raxml", "iqtree", "mrbayes", "newick", "tree-of-life",
    "speciation", "selection-analysis", "natural-selection", "admixture",
    "ancient-dna", "adna", "paleogenomics",
    # Microbiome & metagenomics
    "metagenomics", "metagenome", "metagenomic", "microbiome", "microbiota", "microbial-ecology",
    "microbiology", "microbial-genomics", "16s", "16s-rrna", "16s-rrna-gene", "amplicon",
    "amplicon-sequencing", "qiime2", "qiime", "dada2", "mothur", "metatranscriptomics",
    "metaproteomics", "metagenome-assembled-genomes", "mags", "binning", "taxonomic-classification",
    "taxonomic-profiling", "antimicrobial-resistance", "antibiotic-resistance", "plasmids",
    "bacteria", "bacterial-genomics", "prokaryotes", "archaea", "fungi", "mycology", "virology",
    "viral-genomics", "virome", "phage", "bacteriophage", "bacteriophages",
    "sars-cov-2", "influenza", "hiv", "pathogen", "pathogen-genomics", "genomic-surveillance",
    # Ecology & biodiversity
    "ecology", "biodiversity", "conservation-biology", "species-distribution-modeling",
    "species-distribution-models", "sdm", "ecological-niche-modeling", "gbif", "inaturalist",
    "biological-taxonomy", "macroecology", "community-ecology", "population-ecology",
    "ecological-modelling", "ecological-modeling", "bioacoustics", "animal-sounds", "birdsong",
    "bird-sounds", "camera-traps", "camera-trap", "wildlife", "wildlife-conservation",
    "animal-movement", "movement-ecology", "biologging", "telemetry-data", "occupancy-models",
    "ebird", "botany", "plants", "plant-science", "plant-biology", "entomology", "insects",
    "zoology", "ornithology", "marine-biology", "limnology", "dendrology", "herbarium",
    "darwin-core", "edna", "environmental-dna", "metabarcoding", "dna-barcoding", "ecoinformatics",
    # Systems & synthetic biology
    "sbml", "sbol", "cellml", "kinetic-modeling", "kinetic-model", "biochemical-networks",
    "biochemical-reactions", "metabolic-modeling", "metabolic-network", "metabolic-networks",
    "genome-scale-metabolic-model", "genome-scale-models", "fba", "flux-balance-analysis",     "cobrapy", "constraint-based-modeling", "pathway-analysis", "biological-pathways",
    "biological-networks", "kegg", "reactome", "wikipathways", "network-biology", "cell-signaling",
    "gene-circuits", "genetic-circuits", "genetic-design-automation", "igem", "dna-assembly",
    "dna-design", "agent-based-modeling-biology", "multicellular", "cell-simulation", "tissue-modeling",
    "virtual-cell", "whole-cell-model",
    # Biomedical & genetics
    "gwas", "genome-wide-association", "statistical-genetics", "genetic-association", "polygenic-risk-score",
    "heritability", "fine-mapping", "mendelian-randomization", "qtl", "genotyping", "genotype",
    "plink", "linkage-disequilibrium", "human-genetics", "medical-genetics",
    "clinical-genomics", "clinical-genetics", "variant-annotation", "variant-interpretation",
    "acmg", "clinvar", "rare-disease", "rare-diseases", "precision-medicine", "cancer-genomics",
    "oncology", "tumor", "tumour", "somatic-mutations", "somatic-variants", "tcga", "cancer",
    "epidemiology", "infectious-disease", "infectious-diseases", "epidemic-model", "epidemic-modeling",
    "epidemic-simulation", "sir-model", "seir", "covid-19-modeling", "outbreak", "immunology",
    "immunoinformatics", "tcr", "tcr-seq", "bcr", "immune-repertoire", "airr", "hla", "mhc",
    "epitope-prediction", "neoantigen", "vaccine-design", "pharmacogenomics", "pharmacogenetics",
    "drug-target-interaction", "drug-repurposing", "biomarkers", "biomarker-discovery", "ehr-genomics",
    # Imaging & neuroscience
    "bioimage-analysis", "bioimage", "bioimaging", "microscopy", "fluorescence-microscopy",
    "light-microscopy", "electron-microscopy", "cell-segmentation", "nuclei-segmentation",
    "cell-tracking", "image-cytometry", "imagej", "fiji", "napari", "cellprofiler", "qupath",
    "histopathology", "digital-pathology", "computational-pathology", "whole-slide-images",
    "whole-slide-imaging", "medical-imaging", "medical-image-analysis", "medical-image-segmentation",
    "radiology", "radiomics", "dicom", "nifti", "monai", "neuroscience", "computational-neuroscience",
    "neuroimaging", "mri", "fmri", "dmri", "diffusion-mri", "eeg", "ecog", "brain-imaging",
    "connectomics", "connectome", "electrophysiology", "spike-sorting", "neuropixels",
    "calcium-imaging", "two-photon", "patch-clamp", "neural-data", "neurophysiology",     "spiking-neural-networks", "neuron-simulation", "neural-modeling", "neuroinformatics",     "pose-estimation-animals", "animal-behavior", "animal-behaviour", "behavioral-neuroscience",
    "deeplabcut", "markerless-tracking", "ethology",
    # AI for biology
    "protein-language-model", "protein-language-models", "protein-lm", "biological-sequence-models",
    "genomic-language-model", "dna-language-model", "biology-foundation-model", "single-cell-foundation-model",
    "ai4bio", "ai-for-biology", "ai-for-science-biology", "deep-learning-genomics", "machine-learning-biology",
    "bioml", "biomedical-nlp", "bionlp", "biomedical-text-mining", "clinical-nlp", "named-entity-recognition-biomedical",
    "drug-discovery", "computational-drug-discovery", "virtual-screening", "bioactivity",
    # Drug discovery, medicinal chemistry & cheminformatics (kept specific: broad "chemistry"
    # and "molecular-dynamics" stay ambiguous so materials/quantum-chemistry repos are excluded)
    "cheminformatics", "chemoinformatics", "drug-design", "computational-drug-design",
    "structure-based-drug-design", "ligand-based-drug-design", "medicinal-chemistry",
    "drug-screening", "fragment-based-drug-discovery", "qsar", "qspr", "admet", "adme",
    "drug-property-prediction", "molecular-property-prediction", "toxicity-prediction",
    "retrosynthesis", "retrosynthetic-analysis", "reaction-prediction", "reaction-informatics",
    "reaction-mapping", "synthesis-planning", "de-novo-drug-design", "de-novo-molecule-generation",
    "molecule-generation", "molecular-generation", "chemical-language-models", "rdkit",
    "openbabel", "chemical-database", "chemistry-database", "chembl", "pubchem",
    "chemical-informatics", "conformer-generation", "3d-molecule-generation", "smiles",
    "binding-affinity", "protein-ligand-binding", "in-silico-drug-discovery",
    # Infrastructure
    "nextflow", "nf-core", "snakemake", "snakemake-workflow", "snakemake-wrapper", "galaxy-tool",
    "galaxyproject", "galaxy-workflow", "cwl", "common-workflow-language", "wdl", "cromwell",
    "workflow-bioinformatics", "bioconda", "biocontainers", "bioconductor", "bioconductor-package",
    "biopython", "bioperl", "biojava", "biojulia", "bioruby", "rust-bio", "scikit-bio", "pysam",
    "genome-browser", "igv", "jbrowse", "ucsc-genome-browser", "ensembl", "ncbi", "entrez", "uniprot",
    "biomart", "gene-expression-omnibus", "omics", "multi-omics", "multiomics",
    "biological-databases", "biological-data", "ontologies-biology", "fair-data-life-sciences",
    # Education & lab
    "bioinformatics-course", "bioinformatics-tutorial", "bioinformatics-training", "rosalind",
    "biology-education", "lab-automation", "laboratory-automation", "lims", "electronic-lab-notebook",
    "opentrons", "liquid-handling", "bioprocess", "fermentation", "biomanufacturing",
}

AMBIGUOUS_TOPICS = {
    # "data-integration" names ETL tools (Airflow, Airbyte, Hudi) far more often than omics integration
    "data-integration",
    "assembly", "evolution", "brain", "conservation", "taxonomy", "homology", "pdb", "esm", "virus", "viruses", "bam", "vcf", "msa",
    "genetic", "genetics", "gene", "genes", "cell", "cells", "evolutionary", "life", "health",
    "healthcare", "medical", "medicine", "clinical", "disease", "diseases", "covid", "covid-19",
    "coronavirus", "pandemic", "neural", "image-segmentation", "segmentation", "tracking",
    "pose-estimation", "network-analysis", "graph", "simulation", "agent-based-modeling", "abm",
    "sequence", "sequences", "alignment", "assembly-language", "kmeans", "clustering",
    "dimensionality-reduction", "umap", "tsne", "statistics", "r-package", "data-science",
    "deep-learning", "machine-learning", "transformer", "foundation-model", "language-model",
    "drug", "chemistry", "molecular-dynamics", "docking", "biophysics", "imaging", "image-analysis",
    "time-series", "signal-processing", "ontology", "knowledge-graph",
}

MEGA_NON_BIO_ORGS = {
    "bytedance", "google", "google-research", "microsoft", "facebook", "meta", "openai", "anthropic",
    "ollama", "langchain-ai", "vllm-project", "paddlepaddle", "sindresorhus", "vinta", "karpathy",
    "nvidia", "adobe", "apache", "aws", "amazon", "aws-samples", "apple", "ibm", "intel",
    "huggingface", "pytorch", "tensorflow", "keras-team", "significant-gravitas", "run-llama",
    "ocornut", "geerlingguy", "practical-tutorials", "awesomedata", "josephmisiti", "fffaraz",
    "vsouza", "kde", "gnome", "electron", "mozilla", "unity-technologies", "godotengine", "epicgames",
    "valvesoftware", "dotnet", "azure", "azure-samples", "googlecloudplatform", "kubernetes",
    "hashicorp", "vercel", "jetbrains", "github", "biomejs", "darwin", "apple-oss-distributions",
    "gitkraken", "krakenjs", "salmon-ui", "spotify", "netflix", "twitter", "alibaba", "tencent",
    "baidu", "ultralytics", "open-mmlab", "lllyasviel", "comfyanonymous", "automatic1111",
}

HARD_BLOCKED_REPOS = {
    "biomejs/biome", "rome/tools", "apple-oss-distributions/xnu", "apple/darwin-xnu",
    "gitkraken/vscode-gitlens", "krakenjs/kraken-js", "krakenjs/zoid", "kraken-io/kraken-node",
    "evolution-ui/evolution", "gnome/evolution", "evolutionapi/evolution-api", "atlas-engineer/nyxt",
    "virustotal/yara", "virustotal/vt-py", "ytisf/thezoo", "vxunderground/malwaresourcecode",
    "genie-ai/genie", "salesforce/genie", "pathwaycom/pathway", "pathwaycom/llm-app",
    "cellularprivacy/android-imsi-catcher-detector", "mendel-labs/mendel", "dnaspider/dnaspider",
    "phage-org/phage", "plague-inc/plague", "protein-app/protein", "clinicaltrialsgov/clinicaltrials",
    "spotify/annoy", "hpcaitech/colossalai", "nature-of-code/noc-book-2", "nature-of-code/noc-examples-processing",
    "bloomberg/memray", "evolution-gaming/evolution", "seed-labs/seed", "seedlang/seedlang",
}

TRAP_KEYWORDS = [
    # Product homonyms
    "biome linter", "biome formatter", "biomejs", "rome tools", "darwin kernel", "xnu kernel",
    "macos darwin", "darwin-xnu", "gitkraken", "kraken exchange", "kraken api", "kraken.com",
    "krakenjs", "kraken-js", "salmon ui", "evolution api", "evolution mail", "gnome evolution",
    "whatsapp api", "pathway streaming", "pathway.com", "genie ai", "genie framework", "dna of the company",
    "brand dna", "product dna", "design dna", "code dna", "genome of code", "mendel ai",
    "cell phone", "cellphone", "cellular network", "cellular modem", "cell tower", "imsi catcher",
    "spreadsheet cell", "jupyter cell", "notebook cell", "table cell", "excel cell",
    "computer virus", "antivirus", "anti-virus", "malware", "ransomware", "trojan", "botnet",
    "virustotal", "yara rules", "worm virus", "keylogger", "rootkit", "exploit kit",
    "mutation testing", "mutation test", "mutant testing", "pitest", "stryker mutator",
    "genetic algorithm", "genetic algorithms", "genetic programming", "evolutionary algorithm",
    "evolutionary algorithms", "evolution strategies", "evolutionary computation", "neuroevolution",
    "neat-python", "differential evolution", "particle swarm", "swarm intelligence", "ant colony",
    "artificial life", "cellular automata", "cellular automaton", "game of life", "conway",
    "bloom filter", "seed phrase", "mnemonic seed", "random seed", "seed data", "database seed",
    "seeder", "seeding script", "data seeding", "clone wars", "dna storage startup",
    "fitness tracker", "fitness app", "workout tracker", "workout app", "gym app", "calorie counter",
    "diet app", "meal planner", "nutrition tracker", "step counter", "sleep tracker", "habit tracker",
    "health app", "healthkit", "google fit", "fitbit api", "apple health", "period tracker",
    "hospital management", "hospital management system", "clinic management", "pharmacy management",
    "patient management system", "doctor appointment", "appointment booking", "telemedicine app",
    "medical store", "blood bank management", "covid tracker", "covid-19 tracker", "covid dashboard",
    "covid-19 dashboard", "corona tracker", "contact tracing app", "contact-tracing app", "exposure notification",
    "vaccine slot", "vaccine appointment", "cowin", "mask detection", "face mask detection", "social distancing",
    "plague inc", "pandemic game", "zombie", "virus game",
    "neural network library", "neural network framework", "neural style transfer", "style transfer",
    "image classification tutorial", "mnist", "cifar", "imagenet", "yolo", "object detection",
    "face recognition", "face detection", "facial recognition", "emotion recognition", "deepfake",
    "stable diffusion", "comfyui", "lora training", "llm agent", "agent framework", "rag pipeline",
    "chatbot", "prompt engineering", "coding agent", "copilot",
    "wordpress", "shopify", "woocommerce", "discord bot", "telegram bot", "chrome extension",
    "browser extension", "vscode theme", "vscode-theme", "icon pack", "wallpaper", "ui kit",
    "react components", "ui components", "css framework", "tailwind template", "landing page",
    "portfolio website", "personal website", "resume template", "spotify", "music player",
    "game engine", "game-engine", "gamedev", "game development", "unity3d", "unity game",
    "unreal engine", "godot", "minecraft", "roblox", "fivem", "video game", "rpg maker", "game jam",
    "cryptocurrency", "blockchain", "erc20", "solidity", "ethereum", "defi", "web3", "bitcoin",
    "solana", "nft", "smart contract", "trading bot", "stock prediction", "forex", "quant trading",
    "algorithmic trading", "dna trading", "microservices", "spring boot", "spring-boot",
    "kubernetes operator", "helm chart", "astrology", "horoscope", "tarot", "zodiac",
    "spades card game", "card game", "bowtie tie", "salmon recipe", "trinity college", "picard star trek",
    "star trek", "pokemon", "blastoise", "beagle board", "beaglebone", "beagle bone", "canu robot",
    "galaxy s", "samsung galaxy", "galaxy watch", "galaxy buds", "galaxy tab", "orbit-db",
    "phoenix framework", "elixir phoenix", "nest.js", "nestjs", "hive mind", "apache hive",
    "honeycomb.io", "beehiiv", "beekeeper studio", "anaconda navigator", "python anaconda distribution",
    "mamba snake game", "snake game", "python snake", "viper config", "cobra cli", "spf13/cobra",
    "cobra command", "go cobra", "ant design", "antd", "apache ant", "grasshopper rhino",
    "rhino 3d", "jellyfish kubernetes", "octopus deploy", "octopus energy", "kraken tentacle",
    "seurat painting", "pointillism", "monet", "renoir", "cortex xdr", "palo alto cortex",
    "cortex analytics", "cortexproject", "neuralink app", "neural engine", "apple neural engine",
    "neuron framework", "neuron editor", "synapse analytics", "azure synapse", "matrix synapse",
    "element synapse", "mitochondria theme", "dendron notes", "axon framework", "axon server",
    "elixir axon", "skeleton loader", "skeleton ui", "skeletonlabs", "spine animation", "spine runtime",
    "backbone.js", "backbonejs", "nerve framework", "venom bot", "venom-bot", "viral marketing",
    "go viral", "virality", "seo", "growth hacking",
]

STRONG_BIO_TERMS_RE = re.compile(
    r"\b("
    r"bioinformatic\w*|computational biolog\w*|systems biolog\w*|synthetic biolog\w*|molecular biolog\w*|"
    r"cell biolog\w*|developmental biolog\w*|evolutionary biolog\w*|structural biolog\w*|biostatistic\w*|"
    r"biolog(?:y|ical) (?:data|sequences?|networks?|pathways?|images?|systems?|processes|research|databases?|samples?|models?)|"
    r"life sciences?|biomedic\w*|biotechnolog\w*|"
    r"genom(?:e|es|ic|ics)|exomes?|transcriptom\w*|proteom\w*|metabolom\w*|lipidom\w*|epigenom\w*|epigenetic\w*|"
    r"metagenom\w*|microbiom\w*|microbiota|metatranscriptom\w*|interactom\w*|connectom\w*|phenom(?:e|ics)|multi-?omics|"
    r"single[- ]cell|scrna-?seq|snrna-?seq|scatac|cite-seq|spatial (?:transcriptom\w*|omics|genomics|proteomics)|"
    r"visium|merfish|xenium|slide-seq|stereo-seq|"
    r"rna-?seq|chip-?seq|atac-?seq|hi-?c|clip-?seq|ribo-?seq|bisulfite|cut&run|cut&tag|methylation|"
    r"dna (?:sequenc\w*|methylation|binding|replication|repair|damage|motifs?|barcod\w*|assembly|synthesis|storage|origami|reads?)|"
    r"rna (?:sequenc\w*|structure|folding|velocity|binding|splicing|modifications?|editing|secondary)|"
    r"mrna|mirna|microrna|lncrna|ncrna|snorna|trna|rrna|16s|18s|its2?\b|amplicons?|"
    r"sequencing (?:data|reads?|runs?|libraries|platforms?|technolog\w*|errors?|depth|pipelines?)|"
    r"(?:short|long|paired|sequenc\w*)[- ]reads?|nanopore|pacbio|illumina|hifi reads?|basecall\w*|"
    r"read (?:alignment|mapping|mapper|simulat\w*|trimming)|adapter trimming|"
    r"fastq|fasta|bam files?|sam files?|cram files?|vcf|bcf|gff3?|gtf|bed files?|bigwig|newick|nexus files?|"
    r"samtools|bcftools|bedtools|htslib|pysam|picard tools|gatk|bwa|bowtie2?|hisat2?|minimap2|star aligner|"
    r"salmon quant\w*|kallisto|deseq2?|edger|limma|seurat|scanpy|anndata|bioconductor|biopython|bioperl|biojava|"
    r"variant (?:call\w*|annotation|effect\w*|interpretation|detection|discovery|calls)|"
    r"snps?|single nucleotide|indels?|structural variants?|copy[- ]number|mutations? (?:calling|signatures?|burden)|"
    r"somatic (?:mutations?|variants?)|germline (?:variants?|mutations?)|genotyp\w*|haplotyp\w*|"
    r"genome[- ]wide association|gwas|polygenic|heritability|linkage disequilibrium|eqtls?|qtls?|"
    r"genes?(?: expression| regulat\w*| ontology| sets?| families| trees?| prediction| annotation| networks?| editing| therapy| fusions?| drives?| clusters?| essentiality| knockouts?)|"
    r"genetic (?:variants?|variation|association|architecture|code|diversity|map\w*|screens?|circuits?|interactions?|ancestry|testing|disorders?|diseases?)|"
    r"crispr\w*|cas9|cas12|sgrna|guide rna|primer design|plasmids?|cloning|codon|open reading frames?|orfs?|"
    r"transcription factors?|promoters?|enhancers?|chromatin|nucleosomes?|histone\w*|"
    r"protein (?:structures?|folding|design|engineering|sequences?|families|domains?|function\w*|interactions?|complex\w*|"
    r"language models?|structure prediction|dynamics|stability|binding|annotation|databases?|networks?|localization|expression)|"
    r"proteins|peptides?|enzymes?|antibod(?:y|ies)|nanobod(?:y|ies)|epitopes?|antigens?|"
    r"amino acids?|alphafold\w*|rosettafold|esmfold|rosetta|cryo-?em|cryo-?et|crystallograph\w*|"
    r"pdb (?:files?|structures?|entries)|protein data bank|"
    r"phylogen\w*|phylodynamic\w*|coalescen\w*|population genetic\w*|population genomic\w*|molecular evolution|"
    r"natural selection|positive selection|dn/ds|speciation|ancestral (?:states?|sequences?|reconstruction)|"
    r"tree of life|taxonom(?:y|ic) (?:classification|profil\w*|assignment|names?|databases?|ranks?)|"
    r"species (?:distribution|occurrences?|richness|identification|delimitation|trees?|abundance|interactions?)|"
    r"biodiversity|ecolog(?:y|ical)|ecosystems? (?:modell?ing|services|dynamics)|macroecolog\w*|"
    r"conservation biolog\w*|wildlife|bioacoustic\w*|bird (?:songs?|sounds?|calls?|species)|camera traps?|"
    r"animal (?:movement|behaviou?r|tracking|pose|telemetry)|biologging|gbif|inaturalist|darwin core|"
    r"edna|environmental dna|metabarcoding|dna barcod\w*|herbarium|botan\w*|entomolog\w*|ornitholog\w*|"
    r"microb(?:e|es|ial)|bacteri(?:a|al|um)|archaea|prokaryot\w*|eukaryot\w*|fung(?:i|al)|yeasts?|"
    r"virus(?:es)? (?:genomes?|sequences?|evolution|detection|discovery)|viral (?:genomes?|sequences?|evolution|load|genomics)|"
    r"viromes?|bacteriophages?|phages?|pathogens?|antimicrobial resistance|antibiotic resistance|amr genes?|"
    r"sars-cov-2|influenza|hiv|tuberculosis|malaria|plasmodium|"
    r"metabolic (?:networks?|models?|pathways?|flux\w*|reconstruction)|flux balance|cobra(?:py| toolbox)|sbml|sbol|cellml|"
    r"biochemical (?:networks?|reactions?|pathways?|kinetics|models?)|signall?ing pathways?|kegg|reactome|"
    r"gene regulatory networks?|cell (?:types?|lines?|cycle|fate|signall?ing|segmentation|tracking|populations?|"
    r"atlas|states?|differentiation|migration|morphology|culture|clusters?|painting|biology|division|growth)|"
    r"tissues?|organoids?|embryo\w*|stem cells?|neurons?|neuronal|synap(?:se|ses|tic)|dendrit\w*|axon\w*|"
    r"neuroscien\w*|neuroimaging|neurophysiolog\w*|electrophysiolog\w*|spike sorting|spiking neurons?|"
    r"calcium imaging|two-photon|neuropixels|patch[- ]clamp|brain (?:imaging|regions?|atlas|networks?|connectivity|mri)|"
    r"fmri|diffusion mri|eeg|meg|ecog|lfp|cortex|cortical|hippocamp\w*|"
    r"microscop(?:y|e|ic)|fluorescence|confocal|light-sheet|histolog\w*|histopatholog\w*|whole[- ]slide|"
    r"digital pathology|bioimag\w*|nuclei segmentation|medical imag\w*|radiolog\w*|radiomic\w*|"
    r"mri (?:scans?|images?|data|reconstruction|segmentation)|ct scans?|dicom|nifti|"
    r"clinical (?:genomics|variants?|trials?|data|samples?|genetics|notes)|patients?|"
    r"cancer|tumou?rs?|oncolog\w*|leukemia|carcinoma|melanoma|"
    r"epidemiolog\w*|epidemic\w*|outbreaks?|infectious diseases?|transmission (?:dynamics|models?|chains?)|"
    r"compartmental models?|sir models?|seir|"
    r"immun(?:e|ology|ological|otherapy|ogenicity)|t[- ]cells?|b[- ]cells?|tcrs?|bcrs?|immune repertoire\w*|"
    r"hla|mhc|neoantigens?|vaccines?|"
    r"pharmacogenom\w*|pharmacogenetic\w*|drug (?:targets?|discovery|repurposing|response|sensitivity|resistance)|"
    r"biomarkers?|mass spectrometry|lc-ms|ms/ms|tandem mass|peptide identification|"
    r"organisms?|model organisms?|drosophila|arabidopsis|zebrafish|c\. elegans|caenorhabditis|"
    r"mouse (?:genome|brain|models?|strains?)|e\. coli|saccharomyces|"
    r"nextflow|nf-core|snakemake|galaxy (?:tools?|workflows?|project)|common workflow language|cwl workflows?|wdl workflows?|"
    r"uniprot|ensembl|ncbi|refseq|genbank|entrez|biomart|sra (?:data|accessions?|toolkit)|gene expression omnibus|"
    r"genome browsers?|igv|jbrowse|ucsc genome|"
    r"biolog(?:y|ists?)|biological|bio-?molecul\w*|"
    r"enzymatic|kinases?|receptors? (?:binding|ligands?)|ligand binding|binding (?:sites?|affinity|pockets?)"
    r")\b",
    re.IGNORECASE,
)

TRAP_RE = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(re.escape(k) for k in TRAP_KEYWORDS) + r")(?![a-z0-9])",
    re.IGNORECASE,
)

# Optimisation heuristics named after evolution ("genetic algorithm", "NSGA-II") are not biology
EVO_COMPUTING_RE = re.compile(
    r"\b(genetic algorithms?|genetic programming|evolutionary (?:algorithms?|computation|optimi[sz]ation|strateg\w*)|"
    r"neuroevolution|nsga-?(?:ii|iii|2|3)|differential evolution|particle swarm|cma-es|metaheuristics?|"
    r"hyperparameter|travell?ing salesman|knapsack|scheduling problem|vehicle routing)\b",
    re.IGNORECASE,
)

# Generic computer-vision / ML repos that mention a medical or biological dataset in passing
GENERIC_ML_RE = re.compile(
    r"\b(mnist|cifar|imagenet|coco dataset|yolo\w*|object detection|face (?:recognition|detection)|"
    r"sentiment analysis|chatbot|large language model|llm|stable diffusion|image classification)\b",
    re.IGNORECASE,
)

# Code hosted on a life-science institution's own forge is biology software by provenance
TRUSTED_BIO_HOSTS = {
    "gitlab.pasteur.fr", "git.embl.de", "gitlab.lcsb.uni.lu", "gitlab.ebi.ac.uk", "gitlab.sib.swiss",
    "gitlab.com/biocontainers", "forgemia.inra.fr", "gitlab.inria.fr/bioinfo", "gitlab.mbb.cnrs.fr",
    "gitlab.bioinf.uni-sb.de", "git.bioconductor.org", "bitbucket.org/biobakery", "gitlab.univ-nantes.fr/bird_pipeline_registry",
}


def _url_host(url: str) -> str:
    m = re.match(r"https?://([^/]+)(/[^/]+)?", (url or "").strip().lower())
    if not m:
        return ""
    host = m.group(1)
    return f"{host}{m.group(2)}" if host in ("bitbucket.org", "gitlab.com") and m.group(2) else host


def _norm_text(repo: dict[str, Any]) -> str:
    parts = [
        repo.get("full_name") or "",
        repo.get("description") or "",
        " ".join(repo.get("topics") or []),
        repo.get("readme_snippet") or "",
    ]
    return " ".join(parts).lower()


# Registries whose every entry is life-science software by construction
BIO_VERTICALS = {"biotools", "bioconductor", "bioconda", "galaxy", "nfcore", "workflowhub", "europepmc", "biorxiv", "academic"}


def score_biology_relevance(
    repo: dict[str, Any],
    signals: set[str],
    seed_entry: dict[str, Any] | None = None,
    bio_orgs: set[str] | None = None,
) -> tuple[bool, int, str]:
    """
    Decide whether a repo/tool from any platform is genuinely biology software.
    Returns (accepted, score, reason).
    """
    full_name = (repo.get("full_name") or "").strip()
    lower_name = full_name.lower()
    unprefixed_name = lower_name.split(":", 1)[1] if ":" in lower_name else lower_name
    owner = unprefixed_name.split("/")[0] if "/" in unprefixed_name else ""
    platform = normalize_platform(repo.get("platform") or "github")
    norm_signals = {ns for s in signals if (ns := normalize_source(s))}

    if lower_name in HARD_BLOCKED_REPOS or unprefixed_name in HARD_BLOCKED_REPOS:
        return False, -100, "hard_blocked"

    if seed_entry is not None:
        return True, 120, "seed"

    if repo.get("is_fork"):
        return False, -50, "fork"

    desc = (repo.get("description") or "").strip()
    topics = {t.lower() for t in (repo.get("topics") or [])}
    stars = int(repo.get("stars") or 0)
    downloads = int(repo.get("downloads") or 0)
    has_release = bool(repo.get("release_tag"))

    text = _norm_text(repo)
    head_text = f"{lower_name} {desc.lower()} {' '.join(sorted(topics))}"

    trap_hits = TRAP_RE.findall(text)
    bio_hits = STRONG_BIO_TERMS_RE.findall(text)
    unique_bio_hits = {m.lower() for m in bio_hits}
    strict_topic_hits = topics & STRICT_BIO_TOPICS
    in_bio_vertical = bool(norm_signals & BIO_VERTICALS)

    # Homonym traps unless counterbalanced by strong biology evidence
    if trap_hits and len(unique_bio_hits) < 2 and not strict_topic_hits and not in_bio_vertical:
        return False, -40, f"trap:{trap_hits[0].lower()}"
    if trap_hits and len(unique_bio_hits) < 3 and len(strict_topic_hits) <= 1 and not in_bio_vertical:
        strong_trap = {t.lower() for t in trap_hits} & {
            "biome linter", "biomejs", "gitkraken", "kraken exchange", "krakenjs", "darwin kernel", "xnu kernel",
            "antivirus", "malware", "ransomware", "virustotal", "mutation testing", "hospital management",
            "hospital management system", "fitness tracker", "fitness app", "workout tracker", "covid tracker",
            "covid dashboard", "covid-19 dashboard", "contact tracing app", "cowin", "vaccine slot",
            "face mask detection", "mask detection", "game of life", "cellular automata", "genetic algorithm",
            "genetic algorithms", "evolutionary algorithm", "evolutionary algorithms", "neuroevolution",
            "cell phone", "cellular network", "spreadsheet cell", "jupyter cell", "evolution api",
            "astrology", "horoscope", "cryptocurrency", "blockchain", "trading bot", "pathway.com",
        }
        if strong_trap:
            return False, -45, f"trap:{sorted(strong_trap)[0]}"

    # Evolutionary-computation optimisers dressed with an "evolution" or "genetic" topic
    if EVO_COMPUTING_RE.search(head_text) and not strict_topic_hits - {"evolution", "adaptation"} and len(unique_bio_hits) < 3:
        if not in_bio_vertical:
            return False, -40, "trap:evolutionary_computing"

    # Generic CV/ML repos that only mention a biomedical dataset
    if GENERIC_ML_RE.search(head_text) and not strict_topic_hits and len(unique_bio_hits) < 2 and not in_bio_vertical:
        return False, -35, "trap:generic_ml"

    # "virus"/"worm"/"cell" used in the computing sense
    if (topics & {"virus", "viruses", "cell", "cells"}) and not (strict_topic_hits - {"virus", "viruses"}) and len(unique_bio_hits) < 2:
        if re.search(r"\b(malware|antivirus|exploit|payload|windows|android|phone|modem|spreadsheet|excel|jupyter|notebook|table|grid layout|css)\b", text):
            return False, -40, "trap:computing_homonym"

    score = 0
    pure_bio_orgs = ({o.lower() for o in bio_orgs} - MEGA_NON_BIO_ORGS) if bio_orgs else set()
    is_trusted_bio_org = bool(owner and owner in pure_bio_orgs)
    if is_trusted_bio_org:
        score += 35
    if "org" in norm_signals and owner not in MEGA_NON_BIO_ORGS:
        score += 15
    if "joss" in norm_signals:
        score += 15
    if "awesome" in norm_signals:
        score += 15
    if "readme" in norm_signals:
        score += 15
    if norm_signals & {"arxiv", "biorxiv"}:
        score += 20

    # Multi-platform provenance weights (life-science registries vs general platforms)
    if norm_signals & {"biotools", "bioconductor", "nfcore", "galaxy"}:
        score += 35
    if norm_signals & {"bioconda", "workflowhub", "academic"}:
        score += 30
    if "europepmc" in norm_signals:
        score += 30 if (unique_bio_hits or strict_topic_hits) else 15
    if norm_signals & {"rsd", "julia", "matlab", "spack", "debian", "cran"}:
        score += 15
    if norm_signals & {"gitlab", "zenodo", "sourceforge", "pypi", "huggingface", "crates", "npm"}:
        score += 10

    ambig_topic_hits = topics & AMBIGUOUS_TOPICS
    score += min(60, len(strict_topic_hits) * 30)
    if ambig_topic_hits and not strict_topic_hits:
        score += 10

    score += min(45, len(unique_bio_hits) * 15)

    has_trusted_vertical = in_bio_vertical
    preprint_topics = {t for t in topics if t in _ARXIV_TOPIC_TO_SUB or t.startswith("biorxiv-")}
    if preprint_topics and owner not in MEGA_NON_BIO_ORGS and not (stars >= 3000 and not unique_bio_hits and not strict_topic_hits):
        has_trusted_vertical = True
        score += 10
    if _url_host(str(repo.get("url") or "")) in TRUSTED_BIO_HOSTS and not trap_hits:
        has_trusted_vertical = True
        score += 25
    has_clean_bio_org = is_trusted_bio_org and bool(desc) and not trap_hits

    # Reject generic awesome lists lacking explicit biology evidence
    if (
        ("awesome" in norm_signals or "awesome" in lower_name)
        and not unique_bio_hits
        and not strict_topic_hits
        and not has_clean_bio_org
    ):
        return False, score, "awesome_non_bio"

    # Require explicit biology evidence unless from a life-science registry or a clean biology org
    if not unique_bio_hits and not strict_topic_hits and not has_trusted_vertical and not has_clean_bio_org:
        reason = "non_github_no_bio_evidence" if platform != "github" else "no_bio_evidence"
        return False, score, reason

    # A lone generic word ("protein", "cells", "dna") in a big general-purpose repo is not enough.
    # A Bioconda recipe alone does not count either: Bioconda also packages general dependencies
    # (tesseract, aria2, xgboost, jemalloc) that biology tools need but that are not biology software.
    if (
        platform == "github"
        and stars >= 2000
        and not strict_topic_hits
        and len(unique_bio_hits) < 2
        and not (norm_signals & ({"org", "joss", "seed", "arxiv", "biorxiv"} | (BIO_VERTICALS - {"bioconda"})))
    ):
        return False, score, "weak_bio_evidence"

    # Topic-only "bioinformatics" homework dumps with nothing else to go on
    if (
        platform == "github"
        and stars == 0
        and not desc
        and not has_release
        and not (norm_signals & ({"org", "joss", "awesome", "seed", "arxiv", "biorxiv"} | BIO_VERTICALS))
    ):
        return False, 0, "empty_zero_star"

    if platform != "github" and stars == 0 and downloads == 0 and not desc and not has_trusted_vertical:
        return False, 0, "empty_record"

    if score >= 25:
        return True, score, "accepted"

    return False, score, "insufficient_evidence"


# Back-compat aliases (merge/crawler code ported from OpenChemIndex / OpenPhysIndex)
score_relevance = score_biology_relevance


# ---------------------------------------------------------------------------
# Multi-Domain & Subfield Classification Rules
# ---------------------------------------------------------------------------

SUBCATEGORY_RULES: dict[str, list[str]] = {
    # 1. Genomics & Sequence Analysis
    "read-alignment": ["read alignment", "read-alignment", "read mapping", "read mapper", "short read aligner", "aligner", "bwa", "bwa-mem", "bwa-mem2", "bowtie", "bowtie2", "hisat2", "star aligner", "minimap2", "subread", "novoalign", "mapping reads", "fastqc", "multiqc", "fastp", "trimmomatic", "cutadapt", "trim galore", "trim_galore", "adapter trimming", "read trimming", "quality control", "sequencing quality", "read qc", "deduplication", "umi", "umi-tools", "demultiplexing", "demultiplex", "bcl2fastq", "samtools", "sambamba", "picard", "mosdepth", "qualimap", "coverage", "read simulator", "art illumina", "wgsim", "fastq", "bam", "cram"],
    "variant-calling": ["variant calling", "variant-calling", "variant caller", "variant-caller", "snv calling", "snp calling", "indel calling", "gatk", "haplotypecaller", "deepvariant", "freebayes", "bcftools", "strelka", "strelka2", "octopus", "clair3", "longshot", "manta", "delly", "lumpy", "smoove", "sniffles", "cutesv", "svim", "structural variant", "structural variants", "structural-variants", "sv calling", "copy number", "cnv", "cnvkit", "genotyping", "genotyper", "joint genotyping", "vcf", "gvcf", "variant filtering", "phasing", "whatshap", "shapeit", "beagle", "haplotype", "haplotypes", "germline", "small variants", "variant benchmarking", "hap.py", "truvari", "genome in a bottle", "giab"],
    "genome-assembly": ["genome assembly", "genome-assembly", "de novo assembly", "de-novo-assembly", "de novo genome", "assembler", "spades", "megahit", "velvet", "abyss", "soapdenovo", "canu", "flye", "hifiasm", "verkko", "shasta", "wtdbg2", "raven", "nextdenovo", "necat", "miniasm", "unicycler", "trinity", "transcriptome assembly", "scaffolding", "scaffolder", "hi-c scaffolding", "yahs", "salsa", "3d-dna", "polishing", "polisher", "pilon", "racon", "medaka", "busco", "quast", "merqury", "assembly graph", "assembly graphs", "bandage", "de bruijn", "de bruijn graph", "string graph", "telomere-to-telomere", "t2t", "contigs", "gap filling", "haplotype-resolved"],
    "annotation-comparative": ["genome annotation", "genome-annotation", "gene annotation", "gene prediction", "gene finding", "augustus", "braker", "maker", "prokka", "bakta", "pgap", "dfast", "glimmer", "prodigal", "genemark", "funannotate", "repeatmasker", "repeatmodeler", "transposable elements", "transposons", "repeat annotation", "trnascan", "orthology", "orthologs", "orthofinder", "eggnog", "eggnog-mapper", "interproscan", "comparative genomics", "comparative-genomics", "synteny", "mcscan", "jcvi", "pangenome", "pan-genome", "pangenomics", "roary", "panaroo", "pggb", "minigraph", "vg toolkit", "variation graph", "genome graph", "genome graphs", "whole genome alignment", "mummer", "progressivecauchy", "lastz", "cactus", "liftoff", "liftover", "gff", "gff3", "gtf", "gene models"],
    "long-read-sequencing": ["long read", "long reads", "long-read", "long-reads", "nanopore", "oxford nanopore", "ont", "minion", "promethion", "pacbio", "hifi", "ccs", "smrt", "basecalling", "basecaller", "dorado", "guppy", "bonito", "nanopolish", "f5c", "pod5", "fast5", "squiggle", "signal-level", "adaptive sampling", "readfish", "nanoplot", "nanocomp", "nanostat", "chopper", "porechop", "filtlong", "modbam", "modkit", "methylation calling", "direct rna", "ultra-long reads", "pbmm2", "pbsv", "isoseq"],
    "sequence-search": ["sequence search", "homology search", "sequence similarity", "blast", "blast+", "diamond", "mmseqs", "mmseqs2", "hmmer", "hmmsearch", "jackhmmer", "hmm profile", "profile hmm", "pfam", "infernal", "sequence alignment", "pairwise alignment", "multiple sequence alignment", "multiple-sequence-alignment", "msa", "mafft", "muscle", "clustal", "clustalw", "clustal omega", "t-coffee", "kalign", "smith-waterman", "needleman-wunsch", "edlib", "parasail", "ksw2", "wfa", "wavefront alignment", "k-mer", "kmer", "kmers", "k-mers", "minhash", "mash", "sourmash", "jellyfish", "kmc", "bloom filter genomics", "sequence clustering", "cd-hit", "vsearch", "usearch", "sequence index", "fm-index", "suffix array", "bwt"],
    # 2. Transcriptomics & Regulation
    "rnaseq-quantification": ["rna-seq", "rnaseq", "rna seq", "bulk rna-seq", "transcript quantification", "gene quantification", "quantification", "salmon", "kallisto", "rsem", "featurecounts", "htseq", "htseq-count", "stringtie", "cufflinks", "tximport", "count matrix", "expression quantification", "transcriptome", "transcriptomics", "pseudoalignment", "nf-core/rnaseq", "ribosome profiling", "ribo-seq", "3' tag", "quantseq", "tpm", "fpkm", "rpkm"],
    "differential-expression": ["differential expression", "differential-expression", "differential gene expression", "deseq", "deseq2", "edger", "limma", "voom", "sleuth", "dream", "gene set enrichment", "gene-set-enrichment", "gsea", "fgsea", "clusterprofiler", "enrichment analysis", "over-representation", "gene ontology", "gene-ontology", "go enrichment", "goatools", "topgo", "gprofiler", "g:profiler", "enrichr", "pathway enrichment", "volcano plot", "heatmap", "batch effect", "combat", "sva", "removebatcheffect", "wgcna", "co-expression", "coexpression", "expression analysis", "microarray", "affymetrix"],
    "splicing-isoforms": ["splicing", "alternative splicing", "alternative-splicing", "splice", "splice junction", "splice junctions", "rmats", "suppa", "suppa2", "majiq", "leafcutter", "whippet", "spladder", "isoform", "isoforms", "isoform-level", "talon", "flair", "sqanti", "sqanti3", "bambu", "isoseq", "full-length transcripts", "fusion detection", "gene fusion", "gene fusions", "star-fusion", "arriba", "rna editing", "a-to-i editing"],
    "epigenomics": ["epigenomics", "epigenetics", "epigenome", "chip-seq", "chipseq", "chip seq", "atac-seq", "atacseq", "atac seq", "cut&run", "cut&tag", "cutandrun", "cutandtag", "dnase-seq", "mnase-seq", "peak calling", "peak caller", "macs2", "macs3", "homer", "genrich", "seacr", "diffbind", "chromvar", "dna methylation", "methylation", "bisulfite", "bismark", "methylkit", "methyldackel", "wgbs", "rrbs", "5mc", "5hmc", "hi-c", "hic", "micro-c", "chromatin conformation", "3d genome", "3d-genome", "tads", "chromatin loops", "juicer", "cooler", "hicexplorer", "chromatin", "histone", "histone modifications", "deeptools", "bigwig", "chromhmm", "chromatin states", "nucleosome"],
    "regulatory-networks": ["gene regulatory network", "gene regulatory networks", "gene-regulatory-network", "gene-regulatory-networks", "grn", "grn inference", "regulon", "scenic", "pyscenic", "genie3", "grnboost2", "celloracle", "transcription factor", "transcription factors", "tf binding", "motif", "motifs", "motif discovery", "motif-discovery", "motif enrichment", "meme suite", "meme", "fimo", "homer motifs", "jaspar", "position weight matrix", "pwm", "enhancer", "enhancers", "promoter", "promoters", "cis-regulatory", "regulatory elements", "eqtl", "eqtls", "caqtl", "regulatory genomics"],
    "noncoding-rna": ["noncoding rna", "non-coding rna", "ncrna", "lncrna", "mirna", "microrna", "mirnas", "microrna target", "target prediction", "mirdeep", "mirdeep2", "small rna", "small rna-seq", "pirna", "snorna", "circrna", "circular rna", "rna structure", "rna secondary structure", "rna-secondary-structure", "rna folding", "rna-folding", "viennarna", "rnafold", "mfold", "rnastructure", "contrafold", "linearfold", "spotrna", "rfam", "riboswitch", "ribozymes", "rna design", "rna-rna interaction", "trna", "rrna", "rna modification", "m6a", "epitranscriptomics"],
    # 3. Single-Cell & Spatial
    "scrna-analysis": ["single-cell", "single cell", "singlecell", "scrna-seq", "scrnaseq", "scrna", "snrna-seq", "single-cell rna-seq", "single-cell-rna-seq", "scanpy", "seurat", "anndata", "scverse", "singlecellexperiment", "scater", "scran", "monocle", "monocle3", "cellranger", "cell ranger", "starsolo", "alevin", "alevin-fry", "kb-python", "kallisto bustools", "bustools", "doublet", "doublet detection", "scrublet", "doubletfinder", "ambient rna", "soupx", "cellbender", "leiden clustering", "louvain clustering", "umap", "clustering cells", "marker genes", "highly variable genes", "drop-seq", "10x genomics", "10x chromium", "smart-seq", "pseudobulk", "single-cell analysis", "single-cell-analysis", "scrnaseq analysis", "sctransform"],
    "sc-integration-annotation": ["data integration", "batch correction", "batch-correction", "harmony", "scvi", "scvi-tools", "scanvi", "bbknn", "scanorama", "mnn", "fastmnn", "liger", "seurat integration", "reference mapping", "label transfer", "cell type annotation", "cell-type-annotation", "cell annotation", "cell-annotation", "celltypist", "singler", "azimuth", "scarches", "symphony", "cell atlas", "cell-atlas", "human cell atlas", "human-cell-atlas", "tabula sapiens", "cellxgene", "census", "atlas integration", "cell type deconvolution", "deconvolution", "cibersort", "music deconvolution", "bisque", "cell2location", "rctd"],
    "sc-multiomics": ["single-cell multiomics", "single-cell-multiomics", "multiome", "multiomics", "multi-omics", "cite-seq", "cite seq", "asap-seq", "tea-seq", "share-seq", "scatac", "scatac-seq", "scatacseq", "snatac", "archr", "signac", "snapatac", "snapatac2", "episcanpy", "muon", "mudata", "totalvi", "multivi", "mofa", "mofa+", "wnn", "weighted nearest neighbor", "glue", "scglue", "chromatin accessibility", "single-cell atac", "perturb-seq", "crispr screen", "crispr screens", "pertpy", "lineage tracing", "cellular barcoding", "single-cell proteomics", "single-cell dna"],
    "spatial-omics": ["spatial transcriptomics", "spatial-transcriptomics", "spatial omics", "spatial-omics", "spatial genomics", "spatial proteomics", "visium", "visium hd", "xenium", "merfish", "seqfish", "slide-seq", "stereo-seq", "cosmx", "codex", "imc", "imaging mass cytometry", "squidpy", "spatialdata", "giotto", "stlearn", "spacexr", "bayesspace", "spagcn", "tangram", "cellcharter", "banksy", "spatial domains", "spatially variable genes", "spatialde", "spatial statistics", "spatial analysis tissue", "cell segmentation spatial", "baysor", "proseg", "in situ sequencing", "fish probes", "spot deconvolution", "tissue architecture"],
    "trajectory-velocity": ["trajectory inference", "trajectory-inference", "trajectory analysis", "pseudotime", "pseudo-time", "rna velocity", "rna-velocity", "scvelo", "velocyto", "cellrank", "dynamo", "paga", "slingshot", "palantir", "wishbone", "monocle trajectory", "tradeseq", "diffusion pseudotime", "fate mapping", "cell fate", "differentiation trajectory", "lineage inference", "optimal transport cells", "waddington-ot", "moscot", "cell state transitions", "developmental trajectories", "metacells"],
    "cytometry": ["flow cytometry", "flow-cytometry", "cytometry", "mass cytometry", "cytof", "spectral cytometry", "facs", "gating", "automated gating", "flowjo", "flowcore", "flowsom", "cytofkit", "catalyst cytometry", "cytoexplorer", "fcs files", "fcs", "openCyto", "opencyto", "cytonorm", "phenograph", "citrus", "high-dimensional cytometry", "imaging flow cytometry"],
    # 4. Proteomics & Metabolomics
    "ms-proteomics": ["proteomics", "proteome", "mass spectrometry", "mass-spectrometry", "ms/ms", "tandem mass spectrometry", "lc-ms/ms", "peptide identification", "peptide-spectrum match", "psm", "database search", "search engine proteomics", "maxquant", "msfragger", "fragpipe", "comet", "x!tandem", "msgf+", "ms-gf+", "sage", "mascot", "percolator", "philosopher", "openms", "pyopenms", "proteowizard", "msconvert", "mzml", "mzidentml", "mztab", "dia-nn", "diann", "data-independent acquisition", "dia", "swath", "skyline", "spectronaut", "tmt", "itraq", "label-free quantification", "lfq", "msstats", "proteus", "phosphoproteomics", "ptm", "post-translational modification", "post-translational modifications", "de novo peptide sequencing", "casanovo", "glycoproteomics", "crosslinking ms", "xl-ms", "top-down proteomics", "proteogenomics", "spectral library", "pride", "proteomexchange"],
    "metabolomics-lipidomics": ["metabolomics", "metabolome", "untargeted metabolomics", "targeted metabolomics", "lipidomics", "lipidome", "xcms", "mzmine", "msdial", "ms-dial", "metaboanalyst", "gnps", "molecular networking", "sirius", "csi:fingerid", "matchms", "ms2deepscore", "spec2vec", "metabolite identification", "metabolite annotation", "feature detection", "peak picking", "gc-ms", "lc-ms", "nmr metabolomics", "batman nmr", "isotope tracing", "isotopologue", "13c tracing", "fluxomics", "exposomics", "hmdb", "metabolights", "metabolomics workbench", "lipid annotation", "lipidomics pipeline", "volatilome"],
    "protein-function": ["protein function", "protein-function", "protein function prediction", "protein-function-prediction", "function prediction", "go prediction", "deepgo", "protein annotation", "protein-annotation", "enzyme commission", "ec number", "enzyme function", "protein domains", "protein-domains", "domain annotation", "interpro", "pfam domains", "protein families", "subcellular localization", "deeploc", "signal peptide", "signalp", "transmembrane", "tmhmm", "deeptmhmm", "disorder prediction", "intrinsically disordered", "iupred", "protein stability", "mutation effect prediction", "variant effect protein", "deep mutational scanning", "dms", "protein fitness", "fitness landscape", "uniprot annotation", "protein properties"],
    "interactomics": ["protein-protein interaction", "protein-protein interactions", "protein protein interaction", "ppi", "ppi prediction", "ppi network", "interactome", "interactomics", "string database", "string-db", "biogrid", "intact", "affinity purification", "ap-ms", "bioid", "protein complexes", "complex prediction", "protein interaction networks", "binding partners", "yeast two-hybrid", "domain-domain interaction", "protein-dna binding", "protein-rna binding", "rna-binding proteins", "dna-binding proteins", "binding site prediction", "interface prediction"],
    # 5. Structural Biology
    "structure-prediction": ["protein structure prediction", "protein-structure-prediction", "structure prediction", "alphafold", "alphafold2", "alphafold3", "alphafold-multimer", "colabfold", "openfold", "rosettafold", "rosettafold2", "esmfold", "omegafold", "boltz", "boltz-1", "boltz-2", "chai-1", "protenix", "hf3", "unifold", "fastfold", "rna structure prediction", "rnafold 3d", "complex structure prediction", "multimer", "msa generation", "templates", "homology modeling", "homology modelling", "modeller", "swiss-model", "i-tasser", "threading", "contact prediction", "distance prediction", "protein folding", "protein-folding", "fold recognition", "structure prediction pipeline", "pdb predictions", "alphafold database", "afdb"],
    "protein-design": ["protein design", "protein-design", "de novo protein design", "de-novo-protein-design", "protein engineering", "protein-engineering", "rfdiffusion", "rf diffusion", "proteinmpnn", "ligandmpnn", "chroma", "framediff", "genie2", "foldingdiff", "evodiff", "bindcraft", "binder design", "binder", "inverse folding", "sequence design", "esm-if", "antibody design", "antibody-design", "antibody engineering", "nanobody design", "enzyme design", "enzyme-design", "directed evolution", "machine learning guided", "protein optimization", "rosetta design", "pyrosetta", "rosetta", "rosettacommons", "peptide design", "cyclic peptides", "protein generative model", "diffusion protein", "scaffold design", "motif scaffolding", "hallucination"],
    "cryoem-crystallography": ["cryo-em", "cryoem", "cryo em", "cryo-electron microscopy", "single particle analysis", "single-particle", "relion", "cryosparc", "cryodrgn", "cryolo", "topaz picking", "particle picking", "motioncor", "motioncor2", "ctffind", "ctf estimation", "3d reconstruction", "3d classification", "heterogeneity analysis", "cryo-et", "cryoet", "cryo-electron tomography", "subtomogram averaging", "tomogram", "tomography reconstruction", "imod", "warp", "m tomography", "emdb", "density map", "model building", "modelangelo", "phenix", "coot", "ccp4", "ccpem", "refmac", "crystallography", "x-ray crystallography", "x-ray-crystallography", "protein crystallography", "protein-crystallography", "diffraction data", "dials", "xds", "molecular replacement", "phaser", "structure refinement", "electron density", "saxs", "small-angle scattering", "nmr structure", "integrative modeling", "imp"],
    "biomolecular-simulation": ["molecular dynamics", "biomolecular simulation", "biomolecular-simulation", "biomolecular simulations", "md simulation", "md simulations", "protein dynamics", "protein-dynamics", "membrane simulation", "membrane proteins", "membrane-proteins", "lipid bilayer", "gromacs", "amber", "namd", "openmm", "charmm", "charmm-gui", "desmond", "martini", "coarse-grained protein", "coarse grained", "enhanced sampling", "metadynamics", "plumed", "umbrella sampling", "free energy perturbation", "fep", "alchemical", "markov state model", "markov state models", "msm", "pyemma", "deeptime", "mdanalysis", "mdtraj", "cpptraj", "pytraj", "trajectory analysis md", "protein-ligand", "protein-ligand docking", "protein-ligand-docking", "molecular docking", "molecular-docking", "autodock", "autodock vina", "vina", "diffdock", "gnina", "smina", "binding affinity", "binding free energy", "mm/pbsa", "mmpbsa", "virtual screening", "conformational sampling", "brownian dynamics"],
    "structure-analysis-viz": ["protein structure", "protein-structure", "structure analysis", "structural analysis", "structural bioinformatics", "pdb", "protein data bank", "protein-data-bank", "mmcif", "pdbx", "biopython pdb", "gemmi", "pymol", "chimera", "chimerax", "vmd", "molstar", "mol*", "ngl", "nglview", "py3dmol", "3dmol", "jmol", "molecular graphics", "molecular-graphics", "molecular visualization", "structure visualization", "structure alignment", "structural alignment", "tm-align", "tmalign", "us-align", "foldseek", "dali", "secondary structure", "dssp", "solvent accessibility", "freesasa", "pocket detection", "binding pocket", "fpocket", "p2rank", "cavity detection", "electrostatics", "apbs", "pdb2pqr", "hydrogen bonds", "contacts", "structure quality", "molprobity", "ramachandran", "biotite", "prody", "pdbfixer"],
    # 6. Evolution & Phylogenetics
    "phylogenetic-inference": ["phylogenetics", "phylogenetic", "phylogenetic inference", "phylogeny", "phylogenies", "phylogenetic tree", "phylogenetic trees", "phylogenetic-trees", "tree inference", "maximum likelihood tree", "raxml", "raxml-ng", "iq-tree", "iqtree", "iqtree2", "fasttree", "phyml", "mrbayes", "revbayes", "beast", "beast2", "beast x", "exabayes", "phylobayes", "bayesian phylogenetics", "astral", "species tree", "species trees", "gene tree", "gene trees", "coalescent species tree", "phylogenomics", "phylogenomic", "supermatrix", "model selection", "modeltest", "modelfinder", "partitionfinder", "bootstrap support", "trimal", "gblocks", "clipkit", "alignment trimming", "distance methods", "neighbor joining", "neighbor-joining", "upgma", "parsimony", "tnt", "paup", "tree search", "placement", "epa-ng", "pplacer", "phylogenetic placement", "gappa", "usher", "nextstrain"],
    "population-genetics": ["population genetics", "population-genetics", "population genomics", "population-genomics", "popgen", "coalescent", "coalescent simulation", "msprime", "tskit", "tree sequence", "tree sequences", "slim", "forward simulation", "fwdpy11", "simupop", "demographic inference", "demography", "dadi", "moments", "psmc", "msmc", "msmc2", "smc++", "relate", "argweaver", "ancestral recombination graph", "arg", "admixture", "admixtools", "structure software", "fastStructure", "faststructure", "pca population", "eigensoft", "smartpca", "fst", "f-statistics", "selection scan", "selective sweeps", "ihs", "xp-ehh", "selscan", "linkage disequilibrium", "ld decay", "recombination rate", "allele frequencies", "allele frequency", "hardy-weinberg", "effective population size", "ancient dna", "adna", "paleogenomics", "introgression", "gene flow", "local ancestry", "rfmix", "hybridization", "vcftools", "plink population"],
    "molecular-evolution": ["molecular evolution", "molecular-evolution", "evolutionary analysis", "dn/ds", "dnds", "ka/ks", "codon models", "codon model", "paml", "codeml", "hyphy", "datamonkey", "positive selection", "natural selection", "selection analysis", "selection-analysis", "adaptive evolution", "substitution models", "substitution model", "rate heterogeneity", "molecular clock", "divergence time", "divergence times", "dating", "treepl", "mcmctree", "ancestral sequence reconstruction", "ancestral reconstruction", "ancestral states", "ancestral state reconstruction", "comparative methods", "phylogenetic comparative", "phylogenetic signal", "ape", "phytools", "geiger", "caper", "trait evolution", "diversification", "speciation rates", "bamm", "gene family evolution", "cafe", "horizontal gene transfer", "hgt", "gene duplication", "convergent evolution", "evolutionary rates"],
    "phylodynamics": ["phylodynamics", "phylodynamic", "phylogeography", "phylogeographic", "genomic epidemiology", "genomic surveillance", "pathogen phylogenetics", "nextstrain", "augur", "auspice", "treetime", "timetree", "lsd2", "least squares dating", "beast phylodynamics", "birth-death", "skyline", "bayesian skyline", "transmission trees", "transmission tree", "outbreak reconstruction", "transphylo", "pangolin", "nextclade", "lineage assignment", "sars-cov-2 lineages", "variant tracking", "clade assignment", "molecular epidemiology", "viral phylodynamics", "outbreaker"],
    "tree-visualization": ["tree visualization", "phylogenetic tree visualization", "tree viewer", "ggtree", "treeio", "ete", "ete3", "ete toolkit", "dendropy", "bio.phylo", "itol", "figtree", "dendroscope", "archaeopteryx", "phylo.io", "phylocanvas", "taxonium", "treeviewer", "tree drawing", "newick", "newick format", "nexus", "nexml", "phyloxml", "tree manipulation", "tree comparison", "robinson-foulds", "treedist", "tree annotation", "cladogram", "dendrogram", "toytree", "baltic"],
    # 7. Microbiome & Metagenomics
    "amplicon-16s": ["16s", "16s rrna", "16s-rrna", "16s-rrna-gene", "amplicon", "amplicon sequencing", "amplicon-sequencing", "amplicon sequence variants", "asv", "asvs", "otu", "otus", "otu picking", "qiime", "qiime2", "qiime 2", "dada2", "deblur", "mothur", "usearch", "vsearch", "unoise", "its", "its1", "its2", "18s", "metabarcoding", "dna barcoding", "dna-barcoding", "edna", "environmental dna", "environmental-dna", "silva", "greengenes", "greengenes2", "unite database", "rdp classifier", "phyloseq", "microeco", "vegan diversity", "alpha diversity", "beta diversity", "rarefaction", "picrust", "picrust2", "tax4fun", "lefse", "ancom", "ancom-bc", "aldex2", "maaslin", "maaslin2", "songbird", "compositional data", "microbiome differential abundance"],
    "metagenomic-profiling": ["metagenomics", "metagenomic", "metagenome", "metagenomes", "shotgun metagenomics", "taxonomic profiling", "taxonomic-profiling", "taxonomic classification", "taxonomic-classification", "kraken", "kraken2", "krakenuniq", "bracken", "metaphlan", "metaphlan4", "humann", "humann3", "biobakery", "centrifuge", "kaiju", "motus", "sylph", "ganon", "clark", "diamond metagenomics", "megan", "functional profiling", "gene catalog", "metatranscriptomics", "metaproteomics", "microbiome", "microbiota", "gut microbiome", "human microbiome", "microbial community", "microbial communities", "microbial ecology", "microbial-ecology", "strain profiling", "strainphlan", "instrain", "host removal", "metagenomic assembly", "metaspades", "megahit"],
    "binning-mags": ["binning", "metagenomic binning", "metagenome-assembled genomes", "metagenome assembled genomes", "mags", "mag", "metabat", "metabat2", "maxbin", "maxbin2", "concoct", "vamb", "semibin", "semibin2", "comebin", "das tool", "dastool", "metawrap", "checkm", "checkm2", "gunc", "gtdb", "gtdb-tk", "gtdbtk", "drep", "genome dereplication", "bin refinement", "anvio", "anvi'o", "mag quality", "single-copy genes", "genome completeness", "contamination estimation", "nf-core/mag"],
    "microbial-genomics-amr": ["microbial genomics", "microbial-genomics", "bacterial genomics", "bacterial-genomics", "bacteria", "bacterial", "prokaryotic", "prokaryotes", "archaea", "antimicrobial resistance", "antimicrobial-resistance", "amr", "antibiotic resistance", "antibiotic-resistance", "resistance genes", "card database", "rgi", "amrfinder", "amrfinderplus", "resfinder", "abricate", "staramr", "virulence factors", "vfdb", "mlst", "multilocus sequence typing", "cgmlst", "chewbbaca", "serotyping", "plasmid", "plasmids", "plasmid detection", "mob-suite", "plasmidfinder", "mobile genetic elements", "integrons", "crispr arrays", "crisprcasfinder", "prophage", "biosynthetic gene clusters", "antismash", "bigscape", "secondary metabolites", "natural products", "pathogen genomics", "pathogen", "outbreak detection", "snippy", "gubbins", "recombination detection", "core genome", "average nucleotide identity", "ani", "fastani", "skani", "fungi", "fungal", "yeast genomics", "mycology", "tuberculosis", "mycobacterium", "e. coli", "salmonella", "staphylococcus"],
    "virology": ["virology", "virus", "viruses", "viral", "viral genomics", "viral-genomics", "virome", "viromics", "phage", "phages", "bacteriophage", "bacteriophages", "phage annotation", "pharokka", "virsorter", "virsorter2", "vibrant", "checkv", "genomad", "deepvirfinder", "vcontact2", "iphop", "viral discovery", "virus discovery", "viral identification", "viral quasispecies", "intra-host diversity", "ivar", "artic", "artic network", "primer schemes", "tiled amplicon", "sars-cov-2", "sars-cov2", "covid-19 genomics", "influenza", "hiv", "hiv drug resistance", "hepatitis", "dengue", "zika", "ebola", "mpox", "monkeypox", "rsv", "viral consensus", "viral assembly", "viralrecon", "virus host prediction"],
    # 8. Ecology & Biodiversity
    "biodiversity-taxonomy": ["biodiversity", "biodiversity informatics", "biodiversity data", "taxonomy", "taxonomic", "taxonomic names", "taxonomic name resolution", "species names", "nomenclature", "gbif", "rgbif", "pygbif", "inaturalist", "idigbio", "obis", "ebird", "catalogue of life", "itis", "ncbi taxonomy", "taxize", "taxonkit", "ete ncbi taxonomy", "occurrence data", "occurrence records", "specimen data", "natural history collections", "museum collections", "herbarium", "herbaria", "darwin core", "darwin-core", "dwc", "dwca", "bold systems", "barcode of life", "species identification", "species checklist", "red list", "iucn", "conservation status", "plant identification", "plantnet", "insect identification", "fungal taxonomy", "botany", "zoology", "entomology", "ornithology", "herpetology"],
    "species-distribution": ["species distribution", "species distribution modeling", "species distribution model", "species-distribution-modeling", "species distribution models", "sdm", "sdms", "ecological niche", "ecological niche modeling", "niche modeling", "niche modelling", "habitat suitability", "maxent", "maxnet", "biomod", "biomod2", "dismo", "enmeval", "wallace", "elapid", "occupancy", "occupancy models", "occupancy modeling", "unmarked", "range maps", "range shifts", "climate envelope", "bioclim", "worldclim", "chelsa", "joint species distribution", "hmsc", "spatial ecology", "landscape ecology", "connectivity", "circuitscape", "species richness", "macroecology", "biogeography"],
    "bioacoustics-cameratraps": ["bioacoustics", "bioacoustic", "animal sounds", "animal-sounds", "bird sounds", "bird-sounds", "birdsong", "birdnet", "bird song", "bird call", "bird calls", "bat calls", "echolocation", "acoustic monitoring", "passive acoustic monitoring", "pam", "soundscape", "ecoacoustics", "warbleR", "warbler", "seewave", "opensoundscape", "koogu", "whale calls", "marine mammals", "camera trap", "camera traps", "camera-trap", "camera-traps", "megadetector", "wildlife images", "wildlife detection", "animal detection", "species classification images", "zamba", "wildlife insights", "trapper", "timelapse", "wildlife monitoring", "drone wildlife", "aerial surveys", "animal re-identification", "re-identification animals", "wildbook", "photo identification"],
    "population-community-ecology": ["ecology", "ecological", "community ecology", "community-ecology", "population ecology", "population-ecology", "ecological modelling", "ecological-modelling", "ecological modeling", "ecological-modeling", "population dynamics", "population models", "matrix population models", "integral projection models", "ipm", "mark-recapture", "capture-recapture", "distance sampling", "abundance estimation", "food web", "food webs", "trophic", "predator-prey", "lotka-volterra", "species interactions", "mutualistic networks", "ecological networks", "bipartite networks", "community assembly", "functional diversity", "functional traits", "trait-based", "vegan", "ordination", "nmds", "diversity indices", "ecosystem modeling", "ecosystem model", "dynamic vegetation", "forest growth", "forest inventory", "fisheries", "stock assessment", "fisheries models", "conservation", "conservation planning", "marxan", "prioritizr", "restoration ecology", "invasive species", "ecotoxicology", "phenology", "plant ecology"],
    "movement-telemetry": ["animal movement", "animal-movement", "movement ecology", "movement-ecology", "animal tracking", "gps tracking", "telemetry", "biologging", "bio-logging", "accelerometry", "movebank", "move", "amt", "ctmm", "adehabitat", "momentuhmm", "movehmm", "hidden markov movement", "step selection", "resource selection", "home range", "kernel density home range", "migration tracking", "bird migration", "animal migration", "geolocators", "light-level geolocation", "acoustic telemetry", "argos", "satellite tracking", "trajectory analysis animals", "collective animal behavior"],
    # 9. Systems & Synthetic Biology
    "kinetic-modeling-sbml": ["sbml", "systems biology markup language", "kinetic model", "kinetic models", "kinetic modeling", "kinetic-modeling", "kinetic-model", "biochemical kinetics", "biochemical network simulation", "ode model", "ode models", "reaction network", "reaction networks", "chemical reaction networks", "copasi", "tellurium", "libroadrunner", "roadrunner", "antimony", "pysb", "bionetgen", "rule-based modeling", "vcell", "virtual cell", "amici", "pypesto", "data2dynamics", "parameter estimation", "model calibration", "identifiability", "sensitivity analysis", "petab", "biomodels", "sed-ml", "combine archive", "stochastic simulation", "gillespie", "gillespie algorithm", "ssa", "stochastic kinetics", "chemical master equation", "catalyst.jl", "differentialequations biology", "systems pharmacology", "qsp", "pbpk", "pharmacokinetics", "pkpd", "pk/pd", "nonmem", "nlmixr", "mrgsolve"],
    "metabolic-models-fba": ["metabolic model", "metabolic models", "metabolic modeling", "metabolic-modeling", "metabolic modelling", "genome-scale metabolic model", "genome-scale metabolic models", "genome-scale-metabolic-model", "genome scale model", "gem", "gems", "flux balance analysis", "flux-balance-analysis", "fba", "fva", "flux variability", "constraint-based", "constraint-based modeling", "constraint-based-modeling", "cobra", "cobrapy", "cobra toolbox", "cobratoolbox", "raven toolbox", "carveme", "modelseed", "gapseq", "kbase", "memote", "metabolic reconstruction", "gap filling metabolic", "escher", "community modeling", "micom", "smetana", "dynamic fba", "dfba", "enzyme-constrained", "gecko", "13c mfa", "metabolic flux analysis", "flux analysis", "elementary flux modes", "bigg", "metanetx", "metabolic engineering", "strain design", "optknock"],
    "pathway-network-analysis": ["pathway analysis", "pathway-analysis", "biological pathways", "biological-pathways", "pathways", "kegg", "reactome", "wikipathways", "pathway commons", "biopax", "pathview", "biological networks", "biological-networks", "network biology", "network-biology", "network analysis biology", "cytoscape", "cytoscape app", "py4cytoscape", "rcy3", "networkx biology", "igraph biology", "network medicine", "disease modules", "network propagation", "signaling networks", "cell signaling", "cell-signaling", "signaling pathways", "boolean network", "boolean networks", "logical modeling", "ginsim", "maboss", "cellnopt", "omnipath", "decoupler", "progeny", "dorothea", "causal networks", "knowledge graph biology", "biological knowledge graph", "hetionet", "spoke", "ndex"],
    "synthetic-biology": ["synthetic biology", "synthetic-biology", "synbio", "sbol", "sbolcanvas", "genetic circuits", "genetic-circuits", "gene circuits", "gene-circuits", "genetic circuit design", "cello", "genetic design automation", "genetic-design-automation", "igem", "biobricks", "dna assembly", "dna-assembly", "golden gate", "gibson assembly", "cloning", "plasmid design", "primer design", "primer-design", "primer3", "dna design", "dna-design", "codon optimization", "codon usage", "dnachisel", "pydna", "benchling", "snapgene alternative", "plannotate", "crispr design", "guide rna design", "sgrna design", "crispor", "chopchop", "crispr", "crispr-cas9", "crispr screen analysis", "mageck", "base editing", "prime editing", "genome editing", "gene-editing", "biofoundry", "dna synthesis", "dna storage", "riboswitch design", "rbs calculator", "promoter design", "metabolic pathway design", "retrobiosynthesis", "biocatalysis", "cell-free"],
    "multicellular-abm": ["agent-based model", "agent-based modeling", "agent based model", "agent-based-modeling-biology", "multicellular", "multicellular simulation", "multicellular modeling", "cell-based model", "cell-based modeling", "physicell", "chaste", "compucell3d", "morpheus", "biocellion", "tissue simulation", "tissue modeling", "tissue-modeling", "vertex model", "cellular potts", "cellular potts model", "reaction-diffusion", "turing patterns", "morphogenesis", "developmental biology", "developmental-biology", "embryo", "embryogenesis", "pattern formation", "tumor growth model", "tumour growth", "whole-cell model", "whole-cell-model", "cell simulation", "cell-simulation", "virtual cell model", "e-cell", "smoldyn", "mcell", "spatial stochastic", "particle-based reaction-diffusion", "readdy", "mechanobiology", "cell mechanics", "biophysics", "biophysical model", "membrane mechanics", "cytoskeleton", "molecular motors"],
    # 10. Biomedical & Genetics
    "gwas-statistical-genetics": ["gwas", "genome-wide association", "genome wide association", "association study", "association studies", "statistical genetics", "statistical-genetics", "genetic association", "genetic-association", "plink", "plink2", "regenie", "bolt-lmm", "saige", "gcta", "gemma", "fastgwa", "ldsc", "ld score regression", "heritability", "genetic correlation", "polygenic", "polygenic risk score", "polygenic risk scores", "polygenic-risk-score", "prs", "prs-cs", "ldpred", "ldpred2", "prsice", "fine-mapping", "fine mapping", "susie", "finemap", "colocalization", "coloc", "twas", "transcriptome-wide association", "fusion twas", "predixcan", "mendelian randomization", "mendelian-randomization", "twosamplemr", "mr-base", "qtl mapping", "qtl", "eqtl mapping", "matrixeqtl", "tensorqtl", "imputation", "genotype imputation", "impute5", "minimac", "michigan imputation", "beagle imputation", "biobank", "uk biobank", "summary statistics", "gwas summary statistics", "manhattan plot", "qq plot", "linkage analysis", "family-based", "kinship", "relatedness", "king"],
    "clinical-variants": ["clinical genomics", "clinical-genomics", "clinical genetics", "clinical-genetics", "clinical variants", "variant interpretation", "variant-interpretation", "variant annotation", "variant-annotation", "variant effect predictor", "vep", "annovar", "snpeff", "snpsift", "funcotator", "vcfanno", "nirvana", "acmg", "acmg classification", "intervar", "clinvar", "gnomad", "dbsnp", "cadd", "revel", "spliceai", "pathogenicity prediction", "variant prioritization", "exomiser", "phenotype-driven", "hpo", "human phenotype ontology", "rare disease", "rare-disease", "rare diseases", "rare-diseases", "mendelian disease", "diagnostic sequencing", "exome analysis", "exome sequencing", "exome-sequencing", "whole exome", "trio analysis", "de novo mutations", "medical genetics", "medical-genetics", "human genetics", "human-genetics", "precision medicine", "precision-medicine", "genomic medicine", "hgvs", "variant nomenclature", "pharmgkb", "clinical reporting", "hla typing"],
    "cancer-genomics": ["cancer genomics", "cancer-genomics", "cancer", "cancer research", "oncology", "tumor", "tumour", "tumor evolution", "tumour evolution", "somatic", "somatic mutations", "somatic-mutations", "somatic variants", "somatic-variants", "somatic variant calling", "mutect", "mutect2", "strelka somatic", "varscan", "vardict", "tumor-normal", "tumor purity", "purity ploidy", "facets", "ascat", "sequenza", "battenberg", "copy number alterations", "cnv cancer", "gistic", "mutational signatures", "sigprofiler", "deconstructsigs", "maftools", "tcga", "icgc", "pcawg", "cbioportal", "oncokb", "cosmic", "driver genes", "cancer drivers", "dndscv", "clonal evolution", "subclonal", "pyclone", "phylowgs", "tumor phylogeny", "liquid biopsy", "ctdna", "cell-free dna", "cfdna", "tumor mutational burden", "msi", "microsatellite instability", "neoantigen", "neoantigens", "hrd", "pharmacogenomics oncology", "cancer immunology"],
    "epidemiology": ["epidemiology", "epidemiological", "infectious disease", "infectious-disease", "infectious diseases", "infectious-diseases", "epidemic model", "epidemic-model", "epidemic modeling", "epidemic-modeling", "epidemic simulation", "epidemic-simulation", "epidemic", "epidemics", "pandemic modeling", "outbreak", "outbreaks", "outbreak analysis", "compartmental model", "compartmental models", "sir model", "sir-model", "seir", "seir model", "transmission model", "transmission dynamics", "reproduction number", "r0", "rt estimation", "epiestim", "epinow2", "epidemia", "nowcasting", "forecasting epidemics", "disease forecasting", "surveillance data", "disease surveillance", "contact networks", "metapopulation", "gleam", "covasim", "openabm", "epimodel", "vaccination modeling", "malaria modeling", "dengue modeling", "vector-borne", "one health", "survival analysis", "cohort study", "clinical epidemiology", "incidence", "prevalence", "case data"],
    "immunoinformatics": ["immunoinformatics", "immunology", "immunological", "immune", "immune repertoire", "immune-repertoire", "adaptive immune receptor", "airr", "airr-seq", "tcr", "tcr-seq", "t-cell receptor", "t cell receptor", "bcr", "b-cell receptor", "b cell receptor", "antibody repertoire", "repertoire sequencing", "mixcr", "immcantation", "change-o", "igblast", "trust4", "vdjtools", "scirpy", "dandelion", "clonotype", "clonotypes", "vdj", "v(d)j", "hla", "hla typing", "mhc", "mhc binding", "netmhcpan", "mhcflurry", "epitope", "epitopes", "epitope prediction", "epitope-prediction", "t-cell epitope", "b-cell epitope", "antigen presentation", "vaccine design", "vaccine-design", "reverse vaccinology", "immunogenicity", "cytokines", "immune cell deconvolution", "immune profiling", "immunopeptidomics"],
    "pharmacogenomics-drug": ["pharmacogenomics", "pharmacogenetics", "pharmacogenomic", "pgx", "star allele", "star alleles", "cyp2d6", "stargazer", "pharmcat", "aldy", "cypiripi", "drug response", "drug sensitivity", "drug-target interaction", "drug-target-interaction", "drug target", "drug targets", "target identification", "drug repurposing", "drug-repurposing", "drug repositioning", "connectivity map", "cmap", "lincs", "drug discovery", "drug-discovery", "computational drug discovery", "computational-drug-discovery", "bioactivity", "chembl", "drugbank", "biomarker", "biomarkers", "biomarker discovery", "biomarker-discovery", "companion diagnostics", "toxicogenomics", "adverse drug reactions", "pharmacovigilance", "drug combinations", "synergy", "cell line screening", "depmap", "gdsc", "ccle", "perturbation response"],
    # 11. Imaging & Neuroscience
    "bioimage-analysis": ["bioimage analysis", "bioimage-analysis", "bioimage", "bioimaging", "biological image analysis", "microscopy", "microscopy images", "microscopy image analysis", "fluorescence microscopy", "fluorescence-microscopy", "light microscopy", "light-microscopy", "confocal", "light-sheet", "lightsheet", "super-resolution", "smlm", "single-molecule localization", "thunderstorm", "electron microscopy", "electron-microscopy", "volume em", "fib-sem", "imagej", "fiji", "imagej plugin", "fiji plugin", "napari", "napari plugin", "cellprofiler", "ilastik", "icy", "qupath", "omero", "bio-formats", "ome-tiff", "ome-zarr", "ngff", "cell segmentation", "cell-segmentation", "nuclei segmentation", "nuclei-segmentation", "nucleus segmentation", "instance segmentation microscopy", "cellpose", "stardist", "micro-sam", "deepcell", "mesmer", "cell tracking", "cell-tracking", "trackmate", "ultrack", "lineage tracking", "image cytometry", "image-cytometry", "high-content screening", "high content imaging", "cell painting", "deconvolution microscopy", "image restoration", "care", "noise2void", "biapy", "zerocostdl4mic", "bioimage.io", "digital pathology", "digital-pathology", "computational pathology", "computational-pathology", "histopathology", "histology", "whole slide images", "whole-slide-images", "whole slide imaging", "whole-slide-imaging", "wsi", "h&e", "tissue segmentation", "tiatoolbox", "openslide", "clam", "multiple instance learning pathology", "pathology foundation model"],
    "medical-imaging": ["medical imaging", "medical-imaging", "medical image analysis", "medical-image-analysis", "medical image segmentation", "medical-image-segmentation", "medical image", "medical images", "radiology", "radiological", "radiomics", "pyradiomics", "monai", "nnu-net", "nnunet", "totalsegmentator", "3d slicer", "slicer extension", "itk", "simpleitk", "itk-snap", "dicom", "pydicom", "dcm2niix", "nifti", "nibabel", "ct", "ct scan", "ct scans", "computed tomography", "pet", "pet imaging", "x-ray", "chest x-ray", "mammography", "ultrasound imaging", "echocardiography", "retinal imaging", "fundus", "oct", "dermatology images", "lesion segmentation", "tumor segmentation", "organ segmentation", "image registration medical", "ants", "antspy", "elastix", "torchio", "medical deep learning", "clinical imaging", "pacs", "orthanc"],
    "neuroimaging": ["neuroimaging", "brain imaging", "brain-imaging", "mri", "fmri", "functional mri", "resting-state", "resting state fmri", "bold signal", "dmri", "diffusion mri", "diffusion-mri", "diffusion imaging", "dti", "tractography", "dipy", "mrtrix", "mrtrix3", "fsl", "freesurfer", "afni", "spm", "ants brain", "fmriprep", "qsiprep", "nipype", "nilearn", "nibabel", "bids", "bids apps", "brain imaging data structure", "pybids", "brain parcellation", "brain atlas", "cortical surface", "cortical thickness", "surface-based", "connectomics", "connectome", "connectomes", "brain networks", "brain connectivity", "functional connectivity", "structural connectivity", "graph theory brain", "eeg", "meg", "mne", "mne-python", "eeglab", "fieldtrip", "brainstorm", "ecog", "ieeg", "seeg", "source localization", "brain-computer interface", "bci", "erp", "event-related potentials", "eeg preprocessing", "fnirs", "pet brain", "voxel-based morphometry", "brain segmentation", "brain extraction", "skull stripping", "neurovault", "openneuro"],
    "electrophysiology": ["electrophysiology", "electrophysiological", "ephys", "spike sorting", "spike-sorting", "kilosort", "kilosort4", "spikeinterface", "mountainsort", "ironclust", "spyking circus", "phy", "neuropixels", "silicon probes", "extracellular recordings", "multi-electrode array", "mea", "patch clamp", "patch-clamp", "intracellular recordings", "whole-cell recording", "lfp", "local field potential", "local field potentials", "calcium imaging", "calcium-imaging", "two-photon", "two-photon imaging", "suite2p", "caiman", "minian", "deltaf/f", "voltage imaging", "fiber photometry", "neural data", "neural-data", "neurophysiology", "nwb", "neurodata without borders", "pynwb", "dandi", "open ephys", "intan", "spikeglx", "neo", "elephant", "spike trains", "spike train", "neural decoding", "neural recordings", "ecg", "electrocardiogram", "emg", "electromyography", "biosignals", "physiological signals", "hrv", "heart rate variability", "neurokit", "neurokit2"],
    "computational-neuroscience": ["computational neuroscience", "computational-neuroscience", "neuroscience", "neural modeling", "neural-modeling", "neuron model", "neuron models", "neuron simulation", "neuron-simulation", "neural simulation", "neuron simulator", "neuron", "nest", "nest simulator", "brian", "brian2", "genn", "arbor", "netpyne", "moose neural", "spiking neural network", "spiking neural networks", "spiking-neural-networks", "snn", "spiking neurons", "leaky integrate-and-fire", "hodgkin-huxley", "compartmental model neuron", "biophysical neuron", "multicompartment", "neural mass", "neural field", "the virtual brain", "tvb", "whole-brain model", "whole-brain modeling", "brain simulation", "cortical microcircuit", "neural dynamics", "neural population", "neural manifolds", "dynamical systems neuroscience", "rnn neuroscience", "neuroai", "plasticity", "synaptic plasticity", "stdp", "neuromorphic", "neuroinformatics", "neuromorpho", "dendritic", "neuron morphology", "allen brain", "allensdk", "blue brain", "nwb models", "neuroml", "pynn"],
    "behavior-pose": ["animal behavior", "animal-behavior", "animal behaviour", "animal-behaviour", "behavioral neuroscience", "behavioral-neuroscience", "behaviour analysis", "behavior analysis", "behavioral analysis", "ethology", "computational ethology", "pose estimation", "pose-estimation-animals", "animal pose", "animal pose estimation", "markerless", "markerless-tracking", "markerless tracking", "deeplabcut", "sleap", "lightning pose", "dannce", "anipose", "animal tracking video", "multi-animal tracking", "idtracker", "trex", "tracktor", "behavior classification", "behavior segmentation", "keypoint-moseq", "moseq", "b-soid", "simba", "behavioral phenotyping", "rodent behavior", "mouse behavior", "fly behavior", "zebrafish behavior", "open field", "freezing behavior", "bonsai", "bpod", "pybpod", "operant", "behavioral experiments", "psychopy", "psychophysics", "eye tracking", "pupillometry"],
    # 12. AI/ML for Biology
    "protein-language-models": ["protein language model", "protein language models", "protein-language-model", "protein-language-models", "protein lm", "plm", "plms", "esm", "esm2", "esm-2", "esm3", "esm c", "esm-1b", "esm-1v", "prottrans", "prott5", "protbert", "ankh", "progen", "progen2", "protgpt2", "saprot", "prostt5", "protein embeddings", "protein representation learning", "sequence embeddings", "msa transformer", "protein transformer", "zero-shot variant effect", "evolutionary scale modeling", "tranception", "eve model", "protein foundation model"],
    "genomic-deep-learning": ["genomic deep learning", "deep learning genomics", "deep-learning-genomics", "genomics deep learning", "dna language model", "dna-language-model", "genomic language model", "genomic-language-model", "nucleotide transformer", "dnabert", "dnabert-2", "hyenadna", "caduceus", "evo model", "evo 2", "evo2", "enformer", "borzoi", "basenji", "sei", "deepsea", "expecto", "selene", "janggu", "kipoi", "tangermeme", "bpnet", "chrombpnet", "basset", "regulatory sequence model", "sequence-to-function", "sequence to expression", "splice prediction", "deep learning variant effect", "alphamissense", "alphagenome", "deep learning epigenomics", "cnn genomics", "rna language model", "rna-fm", "rnabert", "codon language model"],
    "bio-foundation-models": ["foundation model biology", "biology-foundation-model", "biological foundation model", "single-cell foundation model", "single-cell-foundation-model", "scgpt", "geneformer", "scfoundation", "uce", "universal cell embeddings", "cellplm", "scbert", "transcriptformer", "state model", "virtual cell", "virtual-cell", "cell embeddings", "perturbation prediction", "gears", "cpa", "chemcpa", "scgen", "biomedical foundation model", "multimodal biology", "bio llm", "biology llm", "llm for biology", "ai4bio", "ai-for-biology", "ai for biology", "machine learning biology", "machine-learning-biology", "bioml", "ml for biology", "geometric deep learning biology", "graph neural network biology", "gnn biology", "torchdrug", "deepchem", "deepchem biology", "molecular property biology", "ai scientist biology", "biological agents", "bioagents", "llm agents biology"],
    "biomedical-nlp": ["biomedical nlp", "biomedical-nlp", "bionlp", "biomedical text mining", "biomedical-text-mining", "text mining", "clinical nlp", "clinical-nlp", "biomedical named entity recognition", "named-entity-recognition-biomedical", "biomedical ner", "relation extraction biomedical", "scispacy", "biobert", "pubmedbert", "biomedbert", "biogpt", "biomedlm", "bluebert", "clinicalbert", "medcat", "metamap", "ctakes", "pubtator", "pubmed", "pubmed search", "literature mining", "literature search", "europe pmc", "pmc", "biomedical question answering", "medical llm", "clinical notes", "electronic health records", "ehr", "mimic", "mimic-iii", "mimic-iv", "umls", "snomed", "mesh terms", "biomedical ontologies", "ontology", "ontologies", "obo", "obo foundry", "gene normalization", "literature-based discovery"],
    "bio-ml-benchmarks": ["benchmark", "benchmarks", "benchmarking", "bio benchmark", "biological benchmark", "dataset", "datasets", "biological datasets", "protein dataset", "proteingym", "flip benchmark", "tape benchmark", "peer benchmark", "casp", "cameo", "cami", "cami challenge", "dream challenge", "dream challenges", "open problems", "openproblems", "single-cell benchmark", "scib", "evaluation framework", "leaderboard", "therapeutics data commons", "tdc", "moleculenet biology", "polaris", "kaggle biology", "ml-ready", "training data biology", "data loader genomics", "torch dataset biology", "protein structure datasets", "pdbbind", "binding datasets", "benchmark suite"],
    # 13. Bioinformatics Infrastructure
    "workflow-managers": ["workflow", "workflows", "workflow manager", "workflow management", "workflow-management", "workflow engine", "pipeline", "pipelines", "bioinformatics pipeline", "bioinformatics-pipeline", "bioinformatics pipelines", "bioinformatics workflow", "bioinformatics-workflow", "nextflow", "nf-core", "nf-core pipeline", "nextflow pipeline", "nextflow module", "dsl2", "snakemake", "snakemake-workflow", "snakemake workflow", "snakemake wrapper", "snakemake-wrapper", "galaxy", "galaxy tool", "galaxy-tool", "galaxy tools", "galaxy workflow", "galaxy-workflow", "galaxyproject", "usegalaxy", "planemo", "cwl", "common workflow language", "common-workflow-language", "cwltool", "toil", "wdl", "workflow description language", "cromwell", "miniwdl", "terra", "dockstore", "workflowhub", "ro-crate", "airflow biology", "luigi", "ruffus", "bpipe", "cluster flow", "pipeline framework", "reproducible analysis", "reproducible pipeline", "seqera", "tower", "nf-test", "pipeline template"],
    "formats-io": ["file format", "file formats", "bioinformatics formats", "parser", "parsers", "parsing", "fasta parser", "fastq parser", "bam parser", "vcf parser", "htslib", "pysam", "hts", "rust-htslib", "noodles", "seqan", "seqan3", "seqkit", "seqtk", "bioawk", "csvtk", "bedtools", "bedops", "pybedtools", "pyranges", "bioframe", "genomicranges", "granges", "iranges", "plyranges", "rtracklayer", "bigwig", "pybigwig", "bigbed", "tabix", "bgzip", "bgzf", "cram", "fasta", "fastq", "sam", "bam", "vcf", "bcf", "bed", "gff", "gtf", "gfa", "gfa format", "genbank", "embl format", "mzml", "anndata format", "h5ad", "loom", "zarr", "hdf5 genomics", "parquet genomics", "format conversion", "file conversion", "compression genomics", "spring compression", "sequence compression", "genozip", "indexing", "faidx", "samtools faidx"],
    "databases-apis": ["database", "databases", "biological database", "biological databases", "biological-databases", "genomic database", "api client", "rest api", "api wrapper", "ncbi", "entrez", "e-utilities", "eutils", "ncbi datasets", "ensembl", "ensembl rest", "pyensembl", "biomart", "biomartr", "uniprot", "uniprot api", "pdb api", "rcsb", "ebi", "ebi apis", "embl-ebi", "ena", "european nucleotide archive", "sra", "sra-tools", "sra toolkit", "fasterq-dump", "geo", "geoquery", "gene expression omnibus", "arrayexpress", "biostudies", "tcga data", "gdc client", "gdc", "cellxgene census", "human protein atlas", "gtex", "encode", "encode portal", "roadmap epigenomics", "ucsc api", "string api", "kegg api", "reactome api", "bioservices", "mygene", "mygene.info", "biothings", "intermine", "data portal", "data repository", "metadata", "fair data", "fair", "fair-data-life-sciences", "data download", "ffq", "pysradb", "nf-core/fetchngs", "sequence retrieval", "accession", "identifier mapping", "id conversion", "gene id conversion", "orthology database", "local database", "sql genomics"],
    "genome-browsers-viz": ["genome browser", "genome-browser", "genome browsers", "igv", "igv.js", "igv-reports", "jbrowse", "jbrowse2", "jbrowse 2", "ucsc genome browser", "ucsc-genome-browser", "track hub", "track hubs", "ensembl browser", "higlass", "pygenometracks", "gviz", "karyoploter", "circos", "circlize", "pycirclize", "genome visualization", "genomic visualization", "genomics visualization", "sequence visualization", "alignment viewer", "msa viewer", "jalview", "aliview", "seaview", "sequence logo", "logomaker", "weblogo", "ggseqlogo", "gene structure plot", "gggenes", "dna features viewer", "dnafeaturesviewer", "plasmid map", "manhattan plot visualization", "oncoplot", "lollipop plot", "biological visualization", "bioinformatics visualization", "interactive genomics", "gosling", "genome plot", "synteny plot", "dotplot", "chromosome map", "ideogram", "tablet"],
    "core-libraries": ["biopython", "bioperl", "biojava", "biojulia", "bioruby", "bioconductor", "bioconductor-package", "bioconductor package", "r package bioinformatics", "scikit-bio", "skbio", "rust-bio", "bio.jl", "biosequences", "seqan", "biocore", "bioinformatics library", "bioinformatics toolkit", "bioinformatics tools", "bioinformatics-tools", "bioinformatics tool", "bioinformatics-tool", "bioinformatics", "computational biology", "computational-biology", "biological sequences", "biological-sequences", "sequence analysis", "sequence-analysis", "sequence manipulation", "dna sequence", "dna-sequence", "rna sequence", "protein sequence", "translation", "reverse complement", "gc content", "codon table", "genetic code", "emboss", "biostrings", "genomicfeatures", "bsgenome", "txdb", "annotationhub", "experimenthub", "summarizedexperiment", "biocmanager", "biocparallel", "bioinformatics utilities", "toolkit", "utilities", "command-line tool", "cli tool bioinformatics", "python library", "r package", "julia package"],
    "containers-hpc": ["biocontainers", "bioconda", "conda recipes", "bioconda recipe", "docker", "docker image", "docker images", "singularity", "apptainer", "container", "containers", "galaxy containers", "wave containers", "hpc", "hpc cluster", "slurm", "cluster computing", "cloud computing genomics", "cloud genomics", "aws batch", "google batch", "azure batch", "kubernetes genomics", "gpu acceleration", "gpu-accelerated", "nvidia parabricks", "parabricks", "cuda genomics", "accelerated genomics", "fpga genomics", "simd", "parallel computing bioinformatics", "distributed computing", "spark genomics", "hail", "glow", "adam", "dask genomics", "scalable genomics", "big data genomics", "elastic", "infrastructure", "deployment", "galaxy admin", "ansible galaxy", "reference data", "refgenie", "igenomes", "reference genomes management"],
    # 14. Education, Lab & General
    "education-tutorials": ["tutorial", "tutorials", "bioinformatics tutorial", "bioinformatics-tutorial", "bioinformatics tutorials", "course", "courses", "bioinformatics course", "bioinformatics-course", "training", "bioinformatics training", "bioinformatics-training", "training materials", "workshop", "workshops", "teaching", "education", "educational", "biology education", "biology-education", "lecture notes", "lectures", "textbook", "book", "handbook", "exercises", "homework", "assignment", "assignments", "learning", "learn bioinformatics", "rosalind", "rosalind solutions", "carpentries", "data carpentry", "galaxy training", "gtn", "notebooks", "jupyter notebooks", "jupyter-notebook", "jupyter notebook", "cheat sheet", "cheatsheet", "guide", "beginners", "introduction to", "primer", "teaching materials", "mooc", "coursera", "edx", "summer school", "hackathon", "biohackathon", "interview questions"],
    "awesome-directories": ["awesome", "awesome-list", "awesome list", "awesome-bioinformatics", "awesome bioinformatics", "awesome-single-cell", "awesome single cell", "awesome-biology", "awesome-genomics", "awesome-microbiome", "awesome-cancer", "awesome-neuroscience", "awesome-computational-neuroscience", "awesome-protein", "awesome-protein-design", "awesome-alphafold", "awesome-cryoem", "awesome-phylogenetics", "awesome-ecology", "awesome-biodiversity", "awesome-bioimage-analysis", "awesome-medical-imaging", "awesome-pathology", "awesome-spatial-omics", "awesome-multi-omics", "awesome-nextflow", "awesome-snakemake", "awesome-ai4bio", "awesome-deep-learning-biology", "curated list", "curated-list", "resource list", "resources", "list of tools", "collection of tools", "catalog", "catalogue", "directory", "registry", "living review", "reading list", "paper list", "papers", "survey"],
    "lab-informatics-automation": ["lab automation", "lab-automation", "laboratory automation", "laboratory-automation", "liquid handling", "liquid-handling", "liquid handler", "opentrons", "pylabrobot", "hamilton", "tecan", "robotic", "robot lab", "self-driving lab", "cloud lab", "lims", "laboratory information management", "electronic lab notebook", "electronic-lab-notebook", "eln", "sample tracking", "inventory", "plate reader", "microplate", "plate layout", "qpcr", "pcr", "gel analysis", "gel electrophoresis", "western blot", "elisa", "growth curves", "growth curve", "od600", "microbial growth", "bioprocess", "bioprocessing", "bioreactor", "fermentation", "biomanufacturing", "protocols", "protocols.io", "lab protocols", "lab tools", "labware", "laboratory", "wet lab", "biosafety", "microscope control", "micro-manager", "pycro-manager", "instrument control", "open hardware biology", "diy biology", "biohacking", "open labware"],
    "general-computational": ["computational biology", "computational-biology", "systems", "biology", "biological", "life sciences", "life-sciences", "life science", "life-science", "biomedical", "biomedicine", "bioengineering", "biotech", "biotechnology", "quantitative biology", "mathematical biology", "mathematical-biology", "theoretical biology", "biostatistics", "statistics", "statistical analysis", "data analysis", "data science", "data-science", "scientific computing", "scientific-computing", "research software", "simulation", "modeling", "modelling", "analysis", "visualization", "plotting", "python", "r", "julia", "matlab", "rust", "c++", "java", "toolbox", "framework", "omics", "multi-omics", "multiomics", "integrative analysis", "machine learning", "deep learning", "artificial intelligence"],
    # 15. Drug Discovery, Cheminformatics & Molecular Design
    "cheminformatics-toolkits": ["cheminformatics", "chemoinformatics", "cheminformatic", "rdkit", "rdkit-js", "smiles", "smarts", "inchi", "inchikey", "molecular graph", "molecular graphs", "chemical graph", "molecular representation", "molecule representation", "molecular fingerprint", "molecular fingerprints", "chemical fingerprint", "substructure search", "substructure matching", "chemical structure", "chemical structures", "molecular descriptor", "molecular descriptors", "conformer generation", "conformer ensemble", "tautomer", "stereochemistry", "chemical drawing", "molecule drawing", "2d depiction", "molecule viewer", "molecule visualization", "molecular visualization", "molecule featurization", "molecular featurization", "open babel", "openbabel", "chemfiles", "molfile", "sdf file", "molvs", "pysmiles", "padelpy", "chemcoord", "xyz2mol", "molecular-design-toolkit", "kekule", "scaffoldgraph", "scaffold graph", "mols2grid", "molplotly", "py4chemoinformatics", "moleculargraph", "chemdraft", "asciimol", "obsidian-chem", "chemical toolkit", "chemistry toolkit", "molecular toolkit", "molecule parsing", "chemical parsing", "chemical file format", "chemical file formats", "molecular file format", "molecular file formats"],
    "molecular-docking-screening": ["molecular docking", "molecular-docking", "protein-ligand docking", "protein-ligand-docking", "protein ligand docking", "ligand docking", "ligand-docking", "ligand-protein", "protein-ligand", "protein ligand", "virtual screening", "virtual-screening", "structure-based drug design", "structure-based-drug-design", "autodock", "autodock vina", "autodock-vina", "vina", "diffdock", "gnina", "smina", "docking pose", "docking score", "binding affinity prediction", "binding-affinity", "binding free energy", "binding free-energy", "high-throughput screening", "high throughput screening", "fragment screening", "fragment-based drug discovery", "drug screening", "drug-screening", "virtual screen", "docking engine", "docking server", "blind docking", "covalent docking", "flexible docking", "pocket detection", "binding pocket prediction", "binding site prediction", "ligand binding prediction", "mdock", "dockflow", "dockerscreen", "docking", "docking-tools", "target-guided synthesis"],
    "ai-drug-discovery": ["drug discovery", "drug-discovery", "computational drug discovery", "computational-drug-discovery", "drug design", "drug-design", "computational drug design", "de novo drug design", "de-novo drug design", "de novo molecule", "de-novo molecule", "de novo design", "denovo design", "molecule generation", "molecule-generation", "molecular generation", "molecular-generation", "generative chemistry", "generative molecule", "generative molecules", "chemical language model", "chemical-language-models", "molecular property prediction", "molecular-property-prediction", "molecule property prediction", "deepchem", "chemprop", "torchdrug", "molecular vae", "molencoder", "ai drug discovery", "ai-drug-discovery", "ligand design", "ligand-design", "molecule optimization", "molecular optimization", "generative drug", "generative model molecule", "language model molecule", "reinvent", "reinvent4", "gflownet", "flow matching molecule", "diffusion molecule", "score-based molecule", "molecular transformer", "lstm_chem", "s4-for-de-novo", "de novo drug", "de-novo-drug-design", "de novo molecule generation", "molecule generation model", "molecular design", "drug-like molecule", "druglike molecule", "small molecule design", "small-molecule design", "chemical space exploration", "bayesian optimization chemistry", "bayesian optimization molecular", "experimental design chemistry", "bofire"],
    "admet-qsar-toxicology": ["admet", "admet prediction", "admet properties", "adme", "qsar", "qspr", "quantitative structure-activity", "quantitative structure property", "structure-activity relationship", "structure-property relationship", "toxicity prediction", "toxicity-prediction", "toxicology prediction", "drug toxicity", "drug-toxicity", "hepatotoxicity", "cardiotoxicity", "mutagenicity", "carcinogenicity", "solubility prediction", "permeability prediction", "pharmacokinetics prediction", "pharmacokinetic prediction", "drug-likeness", "druglikeness", "lipinski", "pains", "toxicophore", "tox21", "toxcast", "paccmann", "molecular toxicity", "in silico toxicity", "absorption distribution metabolism", "cyp inhibition", "cyp450 inhibition", "bioactivity prediction", "qsar model", "qsar modeling", "qspr model", "applicability domain", "adme prediction", "toxicity model", "adverse drug reaction prediction", "drug property prediction", "drug-property-prediction", "compound property prediction", "predictive toxicology", "computational toxicology", "chemotoxicity", "skin sensitization", "aqme", "pyada", "kallisto", "papyrus-scripts", "molenc", "zaira-chem", "toxmcp", "e3fp"],
    "chemical-databases-identification": ["chembl", "chembl_webresource_client", "chembl webresource", "chembl api", "chembl web services", "pubchem", "pubchempy", "pubchem api", "chemical database", "chemical-database", "chemistry database", "chemistry-database", "chemical structure search", "chemical search", "chemical similarity", "chemical similarity search", "fpsim2", "gpusimilarity", "cirpy", "chemical identifier", "chemical identifiers", "cas registry", "cas number", "chebi", "chemspider", "zinc database", "zinc15", "unichem", "chemical data", "chemical datasets", "molecule database", "molecular database", "compound library", "compound libraries", "patent chemistry", "patentchem", "compound identification", "metabolite identification", "molecule search", "chemical registry", "bindingdb", "chembl id", "chembl id conversion", "chemical entity", "chemical entities", "chemical registration", "compound database", "molecule dataset", "chemical dataset", "pubchem data", "chembl data", "chemical ontologies", "chembl target", "chemical identifier resolution"],
    "retrosynthesis-reactions": ["retrosynthesis", "retrosynthetic", "retrosynthesis prediction", "retrosynthetic analysis", "retrosynthetic planning", "retrosynthesis tool", "single-step retrosynthesis", "multi-step retrosynthesis", "template-free retrosynthesis", "synthesis planning", "synthesis-planning", "reaction prediction", "reaction-prediction", "reaction outcome", "reaction outcome prediction", "forward reaction prediction", "reaction classification", "reaction mapping", "reaction-mapping", "reaction informatics", "reaction-informatics", "reaction dataset", "reaction datasets", "reaction fingerprints", "rxnfp", "rxnmapper", "rdchiral", "aizynthfinder", "aizynth", "computational organic chemistry", "synthesis route", "synthetic route", "reaction yield prediction", "yield prediction", "reaction condition prediction", "reaction template", "reaction rules", "reaction generation", "chemformer", "reaction prediction model", "reaction representation", "automated synthesis", "retrosynthetic route", "synthesis planning ai", "reaction mechanism prediction", "reaction center", "reaction centre", "reaction similarity", "chemical reactions dataset", "reaction generation model"],
    "molecular-simulation-forcefields": ["force field", "force-field", "force fields", "forcefields", "openff", "openff-toolkit", "openforcefield", "openfe", "openfe-toolkit", "alchemlyb", "pymbar", "free energy perturbation", "free-energy-perturbation", "alchemical free energy", "alchemical-free-energy", "fep", "rbfe", "abfe", "relative binding free energy", "absolute binding free energy", "adaptive sampling", "torchmd", "torchmd-net", "mace-foundations", "mace foundation", "schnetpack", "schnet", "tensorpotential", "tensor potential", "machine learning potential", "mlip", "mlff", "neural network potential", "deepmd", "deepmd-kit", "mbuild", "moltemplate", "forcefield parameterization", "force field parameterization", "force-field parameterization", "topology generation", "vermouth", "martinize", "sgdml", "timemachine", "mdgrad", "mdance", "fastmdxplora", "scoremd", "mdapy", "so3lr", "openforcefield-toolkit", "openff force field", "small molecule force field", "ligand parameterization", "ligand parameters", "charge assignment", "amber tools", "ambertools", "antechamber", "parmchk", "tleap", "gromacs topology", "molecular mechanics parameter", "force field training", "force-field training", "machine learned potential", "machine-learned potential", "ml potential", "ani potential", "ase ani", "schnet potential", "equivariant potential", "coarse-grained martini", "martini force field", "free energy calculation", "free-energy calculation", "binding free energy calculation", "absolute free energy", "relative free energy"],
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_ASCII_ALNUM = frozenset("abcdefghijklmnopqrstuvwxyz0123456789")


def _build_subcategory_patterns() -> dict[str, list[tuple[str, re.Pattern[str]]]]:
    return {
        sub_id: [
            (kw, re.compile(rf"(?<![a-z0-9]){re.escape(kw.lower())}(?![a-z0-9])"))
            for kw in keywords
        ]
        for sub_id, keywords in SUBCATEGORY_RULES.items()
    }


def __getattr__(name: str) -> Any:
    if name == "SUBCATEGORY_PATTERNS":
        patterns = _build_subcategory_patterns()
        globals()["SUBCATEGORY_PATTERNS"] = patterns
        return patterns
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

# Keywords that are only trusted as exact topics (too generic or homonymous for free-text matching)
TOPIC_ONLY_KEYWORDS = {
    "bam", "sam", "bed", "vcf", "gff", "gtf", "cram", "fasta", "fastq", "bcf", "gfa", "loom", "zarr",
    "umi", "cnv", "msa", "mash", "kmc", "ccs", "ont", "smrt", "wfa", "bwt", "dia", "psm", "lfq", "tmt",
    "dms", "ppi", "imp", "fep", "msm", "vina", "arg", "fst", "ihs", "ape", "cafe", "hgt", "ani", "mag",
    "mags", "asv", "asvs", "otu", "otus", "its", "its1", "its2", "pam", "sdm", "sdms", "ipm", "gem",
    "gems", "fba", "fva", "ssa", "qsp", "pbpk", "prs", "qtl", "king", "hpo", "vep", "msi", "hrd",
    "r0", "seir", "hla", "mhc", "tcr", "bcr", "pgx", "cmap", "ct", "pet", "oct", "ants", "spm", "fsl",
    "bids", "bci", "erp", "eeg", "meg", "mea", "lfp", "nwb", "neo", "ecg", "emg", "hrv", "snn", "nest",
    "brian", "arbor", "tvb", "stdp", "neuron", "plm", "plms", "esm", "uce", "cpa", "gears", "ehr",
    "obo", "tdc", "casp", "cami", "scib", "toil", "terra", "luigi", "tower", "gtn", "eln", "lims", "pcr",
    "qpcr", "elisa", "hic", "dti", "mri", "fmri", "gpu", "hpc", "simd", "adam", "glow", "hail",
    "elastic", "salmon", "trinity", "beagle", "canu", "flye", "raven", "maker", "cactus", "velvet",
    "abyss", "kraken", "kraken2", "centrifuge", "spades", "star aligner", "picard", "octopus", "manta",
    "delly", "lumpy", "dragon", "phaser", "coot", "warp", "relion", "chroma", "genie2", "dali", "glue",
    "muon", "census", "symphony", "music deconvolution", "dynamo", "palantir", "wishbone", "comet",
    "sage", "mascot", "skyline", "swath", "sirius", "gnps", "tellurium", "antimony", "copasi", "escher",
    "gecko", "cello", "spoke", "progeny", "dorothea", "hetionet", "nirvana", "cadd", "revel", "susie",
    "coloc", "gemma", "gcta", "regenie", "saige", "fusion twas", "facets", "ascat", "cosmic", "mixcr",
    "trust4", "dandelion", "stargazer", "aldy", "icy", "care", "clam", "ilastik", "monai", "slicer",
    "orthanc", "elastix", "dipy", "afni", "mne", "phy", "kilosort", "suite2p", "caiman", "minian",
    "moose neural", "genn", "netpyne", "pynn", "simba", "bonsai", "bpod", "trex", "evo model", "sei",
    "selene", "janggu", "kipoi", "basset", "state model", "uce", "galaxy", "nextflow", "snakemake",
    "pipeline", "pipelines", "workflow", "workflows", "database", "databases", "parser", "parsers",
    "parsing", "indexing", "dataset", "datasets", "benchmark", "benchmarks", "benchmarking", "toolkit",
    "utilities", "container", "containers", "docker", "infrastructure", "deployment", "translation",
    "tutorial", "tutorials", "course", "courses", "training", "workshop", "workshops", "teaching",
    "education", "educational", "textbook", "book", "handbook", "exercises", "homework", "assignment",
    "assignments", "learning", "guide", "beginners", "primer", "notebooks", "cheat sheet", "cheatsheet",
    "hackathon", "awesome", "resources", "catalog", "catalogue", "directory", "registry", "papers",
    "survey", "systems", "biology", "biological", "statistics", "data analysis", "simulation",
    "modeling", "modelling", "analysis", "visualization", "plotting", "python", "r", "julia", "matlab",
    "rust", "c++", "java", "toolbox", "framework", "machine learning", "deep learning",
    "artificial intelligence", "coverage", "quantification", "heatmap", "templates", "binder",
    "hallucination", "dating", "placement", "move", "connectivity", "phenology", "ordination",
    "inventory", "protocols", "laboratory", "robotic", "microplate", "metadata", "fair", "accession",
    "geo", "ena", "sra", "pdb", "gdc", "encode", "gtex", "ebi", "ncbi", "ensembl", "uniprot", "eutils",
    "tablet", "circos", "ideogram", "dotplot", "motif", "motifs", "promoter", "promoters", "enhancer",
    "enhancers", "isoform", "isoforms", "splice", "dna sequence", "rna sequence", "protein sequence",
    "plasmid", "plasmids", "cloning", "crispr", "dataset", "insight", "x-ray", "ultrasound imaging",
    "pathways", "synergy", "ontology", "ontologies", "pubmed", "pmc", "mimic", "umls", "mesh terms",
    "virus", "viruses", "viral", "phage", "phages", "fungi", "fungal", "bacteria", "bacterial", "immune",
    "tumor", "tumour", "cancer", "somatic", "epidemic", "epidemics", "outbreak", "outbreaks", "incidence",
    "prevalence", "neural data", "neuroscience", "ecology", "ecological", "taxonomy", "taxonomic",
    "biodiversity", "conservation", "botany", "zoology", "entomology", "ornithology", "herpetology",
    "telemetry", "transcriptome", "metagenome", "metagenomes", "microbiome", "microbiota", "multiome",
    "multiomics", "multi-omics", "omics", "dataset", "genotyping", "imputation", "polygenic", "germline",
    "haplotype", "haplotypes", "biomarker", "biomarkers", "embryo", "biophysics", "vdj", "airr",
    "deconvolution", "methylation", "chromatin", "histone", "nucleosome", "phylogeny", "coalescent",
    "admixture", "demography", "skyline", "newick", "nexus", "epitope", "epitopes", "cytokines",
}


def _build_subcategory_index(
    rules: dict[str, list[str]],
    topic_only: set[str] | frozenset[str],
    *,
    lowercase_patterns: bool,
) -> tuple[
    dict[str, list[tuple[int, str, str, int, int, bool, bool]]],
    list[tuple[int, str, re.Pattern[str], bool]],
    dict[str, list[tuple[int, str]]],
]:
    """Build first-token inverted index, non-ASCII-alnum fallback list, and O(1) topic map."""
    token_index: dict[str, list[tuple[int, str, str, int, int, bool, bool]]] = {}
    fallback_entries: list[tuple[int, str, re.Pattern[str], bool]] = []
    topic_to_entries: dict[str, list[tuple[int, str]]] = {}

    entry_id = 0
    for sub_id, keywords in rules.items():
        for kw in keywords:
            pat_kw = kw.lower() if lowercase_patterns else kw
            is_topic_only = kw in topic_only
            if kw == kw.lower():
                topic_to_entries.setdefault(kw, []).append((entry_id, sub_id))

            m = _TOKEN_RE.search(pat_kw)
            if m is None:
                pat = re.compile(rf"(?<![a-z0-9]){re.escape(pat_kw)}(?![a-z0-9])")
                fallback_entries.append((entry_id, sub_id, pat, is_topic_only))
            else:
                first_token = m.group(0)
                token_offset = m.start()
                kw_len = len(pat_kw)
                is_single_token = token_offset == 0 and len(first_token) == kw_len
                token_index.setdefault(first_token, []).append(
                    (entry_id, sub_id, pat_kw, token_offset, kw_len, is_topic_only, is_single_token)
                )
            entry_id += 1

    return token_index, fallback_entries, topic_to_entries


_SUBCATEGORY_TOKEN_INDEX, _SUBCATEGORY_FALLBACK_ENTRIES, _TOPIC_TO_ENTRIES = _build_subcategory_index(
    SUBCATEGORY_RULES, TOPIC_ONLY_KEYWORDS, lowercase_patterns=True
)


def _scan_field(
    text: str,
    matched: set[int],
    sub_scores: dict[str, float],
    weight: float,
    *,
    allow_topic_only: bool = False,
    topic_only_weight: float = 0.0,
) -> None:
    if not text:
        return
    token_index = _SUBCATEGORY_TOKEN_INDEX
    ascii_alnum = _ASCII_ALNUM
    text_len = len(text)
    for m in _TOKEN_RE.finditer(text):
        candidates = token_index.get(m.group(0))
        if not candidates:
            continue
        tok_start = m.start()
        for entry_id, sub_id, kw_pat, token_offset, kw_len, is_topic_only, is_single_token in candidates:
            if entry_id in matched:
                continue
            if is_topic_only and not allow_topic_only:
                continue
            if not is_single_token:
                start = tok_start - token_offset
                end = start + kw_len
                if start < 0 or end > text_len:
                    continue
                if text[start:end] != kw_pat:
                    continue
                if start > 0 and text[start - 1] in ascii_alnum:
                    continue
                if end < text_len and text[end] in ascii_alnum:
                    continue
            matched.add(entry_id)
            pts = topic_only_weight if is_topic_only else weight
            sub_scores[sub_id] = sub_scores.get(sub_id, 0.0) + pts

    if _SUBCATEGORY_FALLBACK_ENTRIES:
        for entry_id, sub_id, pat, is_topic_only in _SUBCATEGORY_FALLBACK_ENTRIES:
            if entry_id in matched:
                continue
            if is_topic_only and not allow_topic_only:
                continue
            if pat.search(text):
                matched.add(entry_id)
                pts = topic_only_weight if is_topic_only else weight
                sub_scores[sub_id] = sub_scores.get(sub_id, 0.0) + pts


def _score_subcategories(
    topic_set: set[str],
    name_text: str,
    desc: str,
    query_hints: str,
    readme: str,
) -> dict[str, float]:
    matched: set[int] = set()
    sub_scores: dict[str, float] = {}
    topic_to_entries = _TOPIC_TO_ENTRIES

    for t in topic_set:
        entries = topic_to_entries.get(t)
        if entries:
            for entry_id, sub_id in entries:
                if entry_id not in matched:
                    matched.add(entry_id)
                    sub_scores[sub_id] = sub_scores.get(sub_id, 0.0) + 5.0

    _scan_field(name_text, matched, sub_scores, 4.0, allow_topic_only=True, topic_only_weight=2.0)
    _scan_field(desc, matched, sub_scores, 3.0)
    _scan_field(query_hints, matched, sub_scores, 3.0)
    _scan_field(readme, matched, sub_scores, 1.5)

    for sub_id in list(sub_scores):
        if sub_id in GENERIC_SUBCATEGORIES:
            sub_scores[sub_id] *= 0.4

    return sub_scores

_FALLBACK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("single-cell-spatial", re.compile(r"(?<![a-z0-9])(single[- ]cell\w*|scrna\w*|spatial (?:transcriptom\w*|omics))(?![a-z0-9])")),
    ("microbiome-metagenomics", re.compile(r"(?<![a-z0-9])(microbiom\w*|metagenom\w*|microb\w*|bacteri\w*|viral|virus\w*|phage\w*|pathogen\w*)(?![a-z0-9])")),
    ("structural-biology", re.compile(r"(?<![a-z0-9])(protein structure\w*|protein fold\w*|protein design|cryo-?em|crystallograph\w*|docking)(?![a-z0-9])")),
    ("proteomics-metabolomics", re.compile(r"(?<![a-z0-9])(proteom\w*|metabolom\w*|lipidom\w*|mass spectromet\w*|peptide\w*)(?![a-z0-9])")),
    ("transcriptomics-regulation", re.compile(r"(?<![a-z0-9])(transcriptom\w*|rna-?seq|gene expression|epigenom\w*|chromatin|methylation|transcription factor\w*)(?![a-z0-9])")),
    ("evolution-phylogenetics", re.compile(r"(?<![a-z0-9])(phylogen\w*|evolution\w*|population genetic\w*|coalescen\w*)(?![a-z0-9])")),
    ("ecology-biodiversity", re.compile(r"(?<![a-z0-9])(ecolog\w*|biodiversity|species|wildlife|conservation|botan\w*|plants?)(?![a-z0-9])")),
    ("biomedical-genetics", re.compile(r"(?<![a-z0-9])(cancer|tumou?r\w*|clinical|disease\w*|patient\w*|epidemi\w*|immun\w*|gwas|drug\w*)(?![a-z0-9])")),
    ("imaging-neuroscience", re.compile(r"(?<![a-z0-9])(microscop\w*|imaging|neuro\w*|brain|neuron\w*|eeg|mri|patholog\w*)(?![a-z0-9])")),
    ("systems-synthetic-biology", re.compile(r"(?<![a-z0-9])(systems biolog\w*|synthetic biolog\w*|metabolic\w*|pathway\w*|signall?ing|kinetic\w*)(?![a-z0-9])")),
    ("ml-ai-biology", re.compile(r"(?<![a-z0-9])(language model\w*|foundation model\w*|transformer\w*|neural network\w*|deep learning)(?![a-z0-9])")),
    ("genomics-sequence", re.compile(r"(?<![a-z0-9])(genom\w*|sequenc\w*|dna|variant\w*|reads?|alignment\w*|assembl\w*)(?![a-z0-9])")),
    ("bioinfo-infrastructure", re.compile(r"(?<![a-z0-9])(pipeline\w*|workflow\w*|database\w*|file format\w*|parser\w*)(?![a-z0-9])")),
]


# arXiv q-bio categories (kept as "arxiv-<cat>" pseudo-topics on records found via paper abstracts);
# bioRxiv subject collections use "biorxiv-<subject>" pseudo-topics
ARXIV_SUBCATEGORY: dict[str, str] = {
    "q-bio.gn": "annotation-comparative",
    "q-bio.qm": "general-computational",
    "q-bio.bm": "biomolecular-simulation",
    "q-bio.mn": "pathway-network-analysis",
    "q-bio.nc": "computational-neuroscience",
    "q-bio.pe": "population-genetics",
    "q-bio.cb": "multicellular-abm",
    "q-bio.sc": "multicellular-abm",
    "q-bio.to": "multicellular-abm",
    "q-bio.ot": "general-computational",
    "biorxiv.bioinformatics": "core-libraries",
    "biorxiv.genomics": "annotation-comparative",
    "biorxiv.genetics": "gwas-statistical-genetics",
    "biorxiv.systems-biology": "kinetic-modeling-sbml",
    "biorxiv.synthetic-biology": "synthetic-biology",
    "biorxiv.neuroscience": "computational-neuroscience",
    "biorxiv.ecology": "population-community-ecology",
    "biorxiv.evolutionary-biology": "molecular-evolution",
    "biorxiv.microbiology": "microbial-genomics-amr",
    "biorxiv.biophysics": "biomolecular-simulation",
    "biorxiv.cancer-biology": "cancer-genomics",
    "biorxiv.immunology": "immunoinformatics",
    "biorxiv.epidemiology": "epidemiology",
    "biorxiv.cell-biology": "bioimage-analysis",
    "biorxiv.developmental-biology": "multicellular-abm",
    "biorxiv.plant-biology": "annotation-comparative",
    "biorxiv.zoology": "biodiversity-taxonomy",
    "biorxiv.molecular-biology": "core-libraries",
}


def arxiv_topic(category: str) -> str:
    cat = category.strip().lower()
    if cat.startswith("biorxiv."):
        return "biorxiv-" + cat.split(".", 1)[1].replace(" ", "-")
    return "arxiv-" + cat.replace(".", "-")


_ARXIV_TOPIC_TO_SUB = {arxiv_topic(k): v for k, v in ARXIV_SUBCATEGORY.items()}


# When no keyword fires, a life-science host or registry says more than the generic fallback does
_PLATFORM_PRIORS: list[tuple[str, tuple[str, str]]] = [
    ("nf-core:", ("bioinfo-infrastructure", "workflow-managers")),
    ("galaxy:", ("bioinfo-infrastructure", "workflow-managers")),
    ("toolshed:", ("bioinfo-infrastructure", "workflow-managers")),
    ("workflowhub:", ("bioinfo-infrastructure", "workflow-managers")),
    ("bioconductor:", ("bioinfo-infrastructure", "core-libraries")),
    ("bioc:", ("bioinfo-infrastructure", "core-libraries")),
    ("bioconda:", ("bioinfo-infrastructure", "core-libraries")),
    ("biotools:", ("bioinfo-infrastructure", "core-libraries")),
    ("debian-med:", ("bioinfo-infrastructure", "core-libraries")),
    ("biojulia/", ("bioinfo-infrastructure", "core-libraries")),
    ("nf-core/", ("bioinfo-infrastructure", "workflow-managers")),
    ("snakemake-workflows/", ("bioinfo-infrastructure", "workflow-managers")),
    ("galaxyproject/", ("bioinfo-infrastructure", "workflow-managers")),
    ("scverse/", ("single-cell-spatial", "scrna-analysis")),
    ("rosettacommons/", ("structural-biology", "protein-design")),
]


def _platform_prior(full_name: str, url: str) -> tuple[str, str] | None:
    for prefix, prior in _PLATFORM_PRIORS:
        if full_name.startswith(prefix):
            return prior
    host = _url_host(url)
    if host in ("git.bioconductor.org", "bioconductor.org"):
        return ("bioinfo-infrastructure", "core-libraries")
    if host and host in TRUSTED_BIO_HOSTS:
        return ("bioinfo-infrastructure", "core-libraries")
    return None


def classify_repo(
    repo: dict[str, Any],
    signals: set[str],
    seed_entry: dict[str, Any] | None = None,
) -> tuple[str, list[str], list[str], bool]:
    """
    Assign (primary_domain, domains_list, subcategories_list, is_awesome_list).
    """
    full_name = (repo.get("full_name") or "").lower()
    desc = (repo.get("description") or "").lower()
    topics = [t.lower() for t in (repo.get("topics") or [])]
    topic_set = set(topics)
    readme = (repo.get("readme_snippet") or "").lower()
    query_hints = " ".join(s for s in signals if ":" in s).lower()

    text = f"{full_name} {desc} {' '.join(topics)} {readme} {query_hints}"

    if seed_entry:
        doms = [d for d in (seed_entry.get("domains") or []) if d in DOMAIN_INDEX]
        subs = [s for s in (seed_entry.get("subcategories") or []) if s in SUBCATEGORY_INDEX]
        if doms:
            is_awesome = "awesome" in full_name or "awesome-directories" in subs
            return doms[0], doms[:3], subs[:4], is_awesome

    # Names split on separators so "awesome-cfd" and "qiskit_metal" match word-wise
    name_text = re.sub(r"[/_.:]", " ", full_name)

    sub_scores = _score_subcategories(topic_set, name_text, desc, query_hints, readme)

    for t in topic_set:
        hint_sub = _ARXIV_TOPIC_TO_SUB.get(t)
        if hint_sub:
            sub_scores[hint_sub] = sub_scores.get(hint_sub, 0) + (1.2 if hint_sub in GENERIC_SUBCATEGORIES else 3.0)

    dom_scores: dict[str, float] = {}
    for sub_id, pts in sub_scores.items():
        dom_id = SUBCATEGORY_LIST[SUBCATEGORY_INDEX[sub_id]]["domain_id"]
        dom_scores[dom_id] = dom_scores.get(dom_id, 0) + pts

    # Generic-only matches defer to a domain-specific fallback pattern when one fires
    only_generic = bool(sub_scores) and set(sub_scores) <= GENERIC_SUBCATEGORIES
    if not dom_scores or only_generic:
        for dom_id, pat in _FALLBACK_PATTERNS:
            if pat.search(text):
                dom_scores[dom_id] = dom_scores.get(dom_id, 0) + 2.5
                break
        if not dom_scores:
            prior = _platform_prior(full_name, str(repo.get("url") or ""))
            dom_id, sub_id = prior or (FALLBACK_DOMAIN, FALLBACK_SUBCATEGORY)
            dom_scores[dom_id] = 1
            sub_scores[sub_id] = 1

    sorted_doms = sorted(dom_scores.items(), key=lambda kv: (-kv[1], kv[0]))
    sorted_subs = sorted(sub_scores.items(), key=lambda kv: (-kv[1], kv[0]))

    # Keep secondary domains only when they carry real weight relative to the primary
    top_score = sorted_doms[0][1]
    domains_out = [d for d, s in sorted_doms[:3] if s >= max(2.0, top_score * 0.34)] or [sorted_doms[0][0]]
    primary_dom = domains_out[0]
    subs_out = [s for s, _ in sorted_subs if SUBCATEGORY_LIST[SUBCATEGORY_INDEX[s]]["domain_id"] in domains_out][:4]

    is_awesome = "awesome" in full_name or "awesome-directories" in subs_out or (
        "awesome" in desc and ("curated" in desc or "list" in desc or "resources" in desc)
    )
    if is_awesome and "general-education" not in domains_out:
        domains_out = (domains_out + ["general-education"])[:3]
        if "awesome-directories" not in subs_out:
            subs_out = (subs_out + ["awesome-directories"])[:4]

    return primary_dom, domains_out, subs_out, is_awesome




# Platforms whose `stars` field holds citation counts rather than stars or likes
CITATION_PLATFORMS = {"journals", "biotools"}


def compute_quality_and_flags(
    repo: dict[str, Any],
    relevance_score: int,
    pushed_days_ago: int,
    created_days_ago: int,
    signals: set[str],
    is_awesome: bool,
) -> tuple[float, int]:
    """
    Return (quality_score, flags_bitmask).
    flags_bitmask:
      bit 0 (1): archived
      bit 1 (2): is_new (created <= 14d OR newly discovered in weekly sync)
      bit 2 (4): is_niche_gem (stars < 60, active <= 365d or released, relevance >= 35)
      bit 3 (8): peer-reviewed (JOSS, Europe PMC software paper, Bioconductor review, or curated flag)
      bit 4 (16): is_awesome_list
      bit 5 (32): is_non_github (platform != "github")
    """
    platform = normalize_platform(repo.get("platform") or "github")
    norm_signals = {ns for s in signals if (ns := normalize_source(s))}
    stars = int(repo.get("stars") or 0)
    downloads = int(repo.get("downloads") or 0)
    archived = bool(repo.get("is_archived"))
    has_release = bool(repo.get("release_tag"))
    has_license = bool(repo.get("license"))
    has_desc = len((repo.get("description") or "").strip()) >= 15
    is_seed = "seed" in norm_signals

    # Normalized multi-platform impact score (0..45)
    if platform == "github":
        impact_pts = min(45.0, math.log10(stars + 1) * 13.5)
    elif platform in ("gitlab", "sourceforge"):
        star_sig = math.log10(stars + 1) * 15.0
        dl_sig = math.log10(downloads + 1) * 7.5 if downloads > 0 else 0.0
        seed_floor = 26.0 if is_seed else 0.0
        impact_pts = min(45.0, max(star_sig, dl_sig, seed_floor))
    elif platform == "huggingface":
        like_sig = math.log10(stars + 1) * 16.0
        dl_sig = math.log10(downloads + 1) * 8.0 if downloads > 0 else 0.0
        bonus = 4.0 if (stars > 0 and downloads > 0) else 0.0
        impact_pts = min(45.0, max(like_sig, dl_sig) + bonus)
    elif platform in ("conda-pypi", "julia-matlab", "bioconductor"):
        star_sig = math.log10(stars + 1) * 13.5
        dl_sig = math.log10(downloads + 1) * 7.2 if downloads > 0 else 0.0
        # Bioconductor packages pass a formal review before acceptance
        base = 20.0 if platform == "bioconductor" else 14.0
        curated_floor = 28.0 if is_seed else (18.0 if (stars == 0 and downloads == 0) else base)
        impact_pts = min(45.0, max(star_sig, dl_sig, curated_floor))
    elif platform == "workflows":
        # stars: GitHub stars of the backing repo (nf-core) when known; downloads: ToolShed installs
        star_sig = math.log10(stars + 1) * 13.5
        dl_sig = math.log10(downloads + 1) * 6.5 if downloads > 0 else 0.0
        curated_floor = 28.0 if is_seed else 18.0
        impact_pts = min(45.0, max(star_sig, dl_sig, curated_floor))
    elif platform in CITATION_PLATFORMS:
        # stars holds citation counts (Europe PMC citedByCount, bio.tools publication citations)
        curated_floor = 28.0 if is_seed else (12.0 if platform == "biotools" else 10.0)
        impact_pts = min(45.0, max(curated_floor, math.log10(stars + 1) * 15.0 + 8.0))
    else:
        # zenodo, academic-web
        curated_floor = 28.0 if is_seed else (20.0 if platform == "academic-web" else 16.0)
        star_dl = max(
            math.log10(stars + 1) * 14.0,
            math.log10(downloads + 1) * 7.5 if downloads > 0 else 0.0,
        )
        impact_pts = min(45.0, max(curated_floor, star_dl))

    if pushed_days_ago >= 9999 and platform != "github":
        recency_pts = 10.0 if (is_seed or platform in ("academic-web", "journals", "biotools", "bioconductor")) else 6.0
    else:
        recency_pts = max(0.0, 22.0 * math.exp(-pushed_days_ago / 365.0))

    hygiene_pts = (8.0 if has_release else 0.0) + (6.0 if has_license else 0.0) + (6.0 if has_desc else 0.0)
    provenance_pts = min(13.0, relevance_score / 10.0)
    archive_penalty = 18.0 if archived else 0.0

    quality = round(min(100.0, max(1.0, impact_pts + recency_pts + hygiene_pts + provenance_pts - archive_penalty)), 1)

    is_new = created_days_ago <= 14 or bool(repo.get("newly_discovered"))
    is_non_github = platform != "github"
    if not is_non_github:
        is_niche_gem = (
            not archived
            and stars < 60
            and (pushed_days_ago <= 365 or has_release)
            and (relevance_score >= 35 or is_seed or bool(norm_signals & {"joss", "org", "arxiv", "biorxiv"}))
        )
    else:
        is_niche_gem = (
            not archived
            and stars < 60
            and downloads < 50_000
            and platform not in CITATION_PLATFORMS
            and (
                pushed_days_ago <= 540
                or has_release
                or is_seed
                or platform in ("zenodo", "bioconductor", "workflows")
            )
            and (relevance_score >= 35 or is_seed)
        )

    is_peer = (
        bool(norm_signals & {"joss", "europepmc", "bioconductor"})
        or (platform == "workflows" and "nfcore" in norm_signals)
        or bool(repo.get("is_peer_reviewed"))
    )

    flags = 0
    if archived:
        flags |= 1
    if is_new:
        flags |= 2
    if is_niche_gem:
        flags |= 4
    if is_peer:
        flags |= 8
    if is_awesome:
        flags |= 16
    if is_non_github:
        flags |= 32

    return quality, flags


def days_since(iso_ts: str | None, now: datetime | None = None) -> int:
    if not iso_ts:
        return 9999
    now = now or datetime.now(timezone.utc)
    try:
        raw = iso_ts.strip()
        if len(raw) == 10 and raw[4] == "-" and raw[7] == "-":
            dt = datetime.fromisoformat(raw).replace(tzinfo=timezone.utc)
        else:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        return max(0, (now - dt).days)
    except Exception:
        return 9999
