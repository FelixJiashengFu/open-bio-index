import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from taxonomy import (  # noqa: E402
    ARXIV_SUBCATEGORY,
    DOMAIN_INDEX,
    DOMAINS,
    PLATFORMS,
    SOURCE_BIT,
    SOURCES,
    SUBCATEGORY_LIST,
    arxiv_topic,
    classify_repo,
    compute_quality_and_flags,
    days_since,
    normalize_platform,
    normalize_source,
    score_biology_relevance,
)


def accepted(repo, signals=("topic",), **kw):
    return score_biology_relevance(repo, set(signals), **kw)[0]


class TaxonomyContractTests(unittest.TestCase):
    def test_fourteen_domains_seventy_four_subfields(self):
        self.assertEqual(len(DOMAINS), 14)
        self.assertEqual(len(SUBCATEGORY_LIST), 74)
        ids = [s["id"] for s in SUBCATEGORY_LIST]
        self.assertEqual(len(ids), len(set(ids)), "subcategory ids must be unique")
        for d in DOMAINS:
            self.assertTrue(d["name_zh"] and d["name_en"] and d["icon"])

    def test_platforms_and_sources_contract(self):
        self.assertEqual(len(PLATFORMS), 12)
        self.assertEqual(PLATFORMS[0]["id"], "github")
        self.assertEqual(len(SOURCES), 29)
        self.assertEqual(SOURCES[:8], ["topic", "readme", "org", "awesome", "joss", "crates", "npm", "seed"])
        for i, s in enumerate(SOURCES):
            self.assertEqual(SOURCE_BIT[s], 1 << i)
        self.assertEqual(normalize_source("nf-core"), "nfcore")
        self.assertEqual(normalize_source("bioc"), "bioconductor")
        self.assertEqual(normalize_source("codeberg"), "gitlab")
        self.assertEqual(normalize_platform("github"), "github")

    def test_arxiv_categories_map_to_known_subfields(self):
        subs = {s["id"] for s in SUBCATEGORY_LIST}
        for cat, sub in ARXIV_SUBCATEGORY.items():
            self.assertIn(sub, subs, f"{cat} -> {sub}")
        self.assertEqual(arxiv_topic("q-bio.GN"), "arxiv-q-bio-gn")


class RelevanceTests(unittest.TestCase):
    def test_flagship_biology_repos_accepted(self):
        cases = [
            {"full_name": "lh3/minimap2", "description": "A versatile pairwise aligner for genomic and spliced nucleotide sequences",
             "topics": ["bioinformatics", "genomics", "sequence-alignment"], "stars": 2000},
            {"full_name": "scverse/scanpy", "description": "Single-cell analysis in Python. Scales to >1M cells.",
             "topics": ["single-cell", "scrna-seq", "transcriptomics"], "stars": 2000},
            {"full_name": "facebookresearch/esm", "description": "Evolutionary Scale Modeling (esm): Pretrained language models for proteins",
             "topics": ["protein", "language-model"], "stars": 3500},
            {"full_name": "MouseLand/cellpose", "description": "a generalist algorithm for cellular segmentation with human-in-the-loop capabilities",
             "topics": ["cell-segmentation", "microscopy"], "stars": 1500},
            {"full_name": "epiforecasts/EpiNow2", "description": "Estimate real-time case counts and time-varying epidemiological parameters",
             "topics": ["epidemiology", "infectious-disease"], "stars": 120},
        ]
        for repo in cases:
            self.assertTrue(accepted(repo), repo["full_name"])

    def test_zero_topic_repo_with_strong_description_accepted(self):
        repo = {"full_name": "someone/rnaseq-de", "description": "Differential gene expression analysis of bulk RNA-seq read counts with DESeq2",
                "topics": [], "stars": 4}
        self.assertTrue(accepted(repo, ("readme",)))

    def test_homonym_traps_rejected(self):
        traps = [
            {"full_name": "biomejs/biome", "description": "A toolchain for web projects, aimed to provide functionalities to maintain them",
             "topics": ["biome", "formatter", "linter"], "stars": 20000},
            {"full_name": "spf13/cobra", "description": "A Commander for modern Go CLI interactions", "topics": ["cobra", "cli"], "stars": 39000},
            {"full_name": "electron/electron", "description": "Build cross-platform desktop apps with JavaScript, HTML, and CSS",
             "topics": ["electron"], "stars": 115000},
            {"full_name": "acme/second-brain", "description": "Obsidian vault template for your second brain", "topics": ["brain", "obsidian"], "stars": 300},
            {"full_name": "acme/ga-trader", "description": "Genetic algorithm to optimise crypto trading strategies", "topics": ["genetic-algorithm", "trading"], "stars": 70},
            {"full_name": "acme/hospital-system", "description": "Hospital management system in PHP and MySQL", "topics": ["hospital", "php"], "stars": 40},
            {"full_name": "acme/asm-tutorial", "description": "x86 assembly language tutorial", "topics": ["assembly", "x86"], "stars": 30},
        ]
        for repo in traps:
            self.assertFalse(accepted(repo), repo["full_name"])

    def test_bioconductor_record_counts_as_biology_evidence(self):
        rec = {"full_name": "bioc:limma", "platform": "bioconductor", "url": "https://bioconductor.org/packages/limma",
               "description": "Linear models and differential expression for microarray and RNA-seq data", "topics": []}
        self.assertTrue(accepted(rec, ("bioconductor",)))


class ClassificationTests(unittest.TestCase):
    def test_general_dependency_in_bioconda_rejected(self):
        # Bioconda packages general libraries too; a recipe alone does not make them biology software
        self.assertFalse(accepted(
            {"full_name": "tqdm/tqdm", "description": "A Fast, Extensible Progress Bar for Python and CLI",
             "stars": 31000, "topics": ["progressbar", "cli", "python"]},
            signals=("bioconda",),
        ))
        self.assertTrue(accepted(
            {"full_name": "lh3/seqtk", "description": "Toolkit for processing sequences in FASTA/Q formats",
             "stars": 1500, "topics": []},
            signals=("bioconda",),
        ))

    def test_etl_data_integration_topic_is_not_biology(self):
        self.assertFalse(accepted(
            {"full_name": "airbytehq/airbyte", "description": "Open-source data movement for ELT pipelines",
             "stars": 22000, "topics": ["data-integration", "etl", "pipeline", "data-engineering"]},
        ))

    def test_classification_routes_to_expected_domains(self):
        cases = [
            ({"full_name": "x/varcall", "description": "Germline variant calling from BAM files producing VCF", "topics": ["variant-calling", "genomics"]}, "genomics-sequence"),
            ({"full_name": "x/sc-annot", "description": "Automated cell type annotation for single-cell RNA-seq", "topics": ["single-cell", "scrna-seq"]}, "single-cell-spatial"),
            ({"full_name": "x/phylo", "description": "Maximum likelihood phylogenetic tree inference", "topics": ["phylogenetics"]}, "evolution-phylogenetics"),
            ({"full_name": "x/16s", "description": "Amplicon 16S rRNA microbiome analysis pipeline", "topics": ["microbiome", "16s"]}, "microbiome-metagenomics"),
        ]
        for repo, want in cases:
            primary, doms, subs, _ = classify_repo(repo, {"topic"})
            self.assertIn(want, doms, f"{repo['full_name']}: {primary} {doms} {subs}")
            for s in subs:
                self.assertIn(s, {x["id"] for x in SUBCATEGORY_LIST})

    def test_seed_entry_overrides_domains(self):
        seed = {"repo": "x/y", "domains": ["structural-biology"], "subcategories": ["protein-design"], "note": ""}
        primary, doms, subs, _ = classify_repo({"full_name": "x/y", "description": "tool"}, {"seed"}, seed_entry=seed)
        self.assertEqual(primary, "structural-biology")
        self.assertIn("protein-design", subs)

    def test_awesome_list_flag(self):
        _, doms, _, is_awesome = classify_repo(
            {"full_name": "x/awesome-bioinformatics", "description": "A curated list of awesome bioinformatics software", "topics": ["awesome-list", "bioinformatics"]},
            {"awesome"},
        )
        self.assertTrue(is_awesome)
        self.assertIn(DOMAINS[DOMAIN_INDEX["general-education"]]["id"], doms)


class QualityTests(unittest.TestCase):
    def test_quality_bounds_archive_penalty_and_release_bonus(self):
        base = {"full_name": "x/y", "platform": "github", "description": "Genome assembly toolkit", "stars": 100,
                "license": "MIT", "release_tag": "v1.0.0", "is_archived": False}
        q0, f0 = compute_quality_and_flags(base, 60, 10, 200, {"topic"}, False)
        q_arch, f_arch = compute_quality_and_flags({**base, "is_archived": True}, 60, 10, 200, {"topic"}, False)
        q_norel, _ = compute_quality_and_flags({**base, "release_tag": ""}, 60, 10, 200, {"topic"}, False)
        self.assertTrue(1.0 <= q0 <= 100.0)
        self.assertAlmostEqual(q0 - q_arch, 18.0)
        self.assertAlmostEqual(q0 - q_norel, 8.0)
        self.assertTrue(f_arch & 1)
        self.assertFalse(f0 & 1)

    def test_days_since_accepts_date_only(self):
        self.assertGreater(days_since("2020-01-01"), 365)
        self.assertGreaterEqual(days_since(""), 0)


if __name__ == "__main__":
    unittest.main()
