import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parents[1]
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import merge_all_platforms as map_mod  # noqa: E402
import taxonomy  # noqa: E402


class MergeDedupTests(unittest.TestCase):
    def test_reclassify_purges_leaks_and_deduplicates_across_doi_homepage_slug(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data_dir = root / "data"
            state_dir = data_dir / "state"
            public_dir = root / "public" / "data"
            cache_dir = root / ".cache"
            for d in (data_dir, state_dir, public_dir, cache_dir):
                d.mkdir(parents=True, exist_ok=True)

            # Minimal sources_config, seeds, non_github_seeds
            (data_dir / "sources_config.json").write_text(
                json.dumps({"bio_orgs": ["scverse", "lh3"]}),
                encoding="utf-8",
            )
            (data_dir / "seeds.json").write_text(
                json.dumps([
                    {
                        "repo": "scverse/scanpy",
                        "domains": ["single-cell-spatial"],
                        "subcategories": ["scrna-analysis"],
                        "note": "Single-cell analysis in Python",
                    }
                ]),
                encoding="utf-8",
            )
            (data_dir / "non_github_seeds.json").write_text(
                json.dumps([
                    {
                        "id": "academic:blast",
                        "full_name": "academic:BLAST+",
                        "platform": "academic-web",
                        "source": "academic",
                        "url": "https://blast.ncbi.nlm.nih.gov/",
                        "github_url": "",
                        "description": "Basic Local Alignment Search Tool for nucleotide and protein sequence similarity search.",
                        "language": "C++",
                        "license": "",
                        "topics": ["blast", "sequence-search"],
                        "domains": ["genomics-sequence"],
                        "subcategories": ["sequence-search"],
                    }
                ]),
                encoding="utf-8",
            )

            # Seed an initial catalog containing 2 valid biology repos + 4 injected non-biology leaks
            langs = [{"name": "Python", "count": 4}, {"name": "Go", "count": 1}, {"name": "C++", "count": 1}]
            lics = [
                {"name": "Unspecified", "count": 1},
                {"name": "Apache-2.0", "count": 3},
                {"name": "MIT", "count": 1},
                {"name": "mit", "count": 1},
            ]
            qc_idx = taxonomy.DOMAIN_INDEX["single-cell-spatial"]
            sub_idx = taxonomy.SUBCATEGORY_INDEX["scrna-analysis"]
            topic_mask = taxonomy.SOURCE_BIT["topic"]
            awesome_mask = taxonomy.SOURCE_BIT["awesome"]

            def mk_row(slug: str, desc: str, stars: int, lang_idx: int, lic_idx: int, mask: int, topics: list[str], hp: str = ""):
                return [
                    slug, desc, stars, 10, lang_idx, lic_idx, 5, "2024-01-01", 0,
                    qc_idx, 1 << qc_idx, [sub_idx], mask, topics, hp, "v1.0", 0, 75.0, 0, "", "",
                ]

            rows = [
                mk_row("scverse/scanpy", "Single-cell analysis in Python. Scales to millions of cells.", 2000, 0, 1, topic_mask, ["single-cell", "bioinformatics"]),
                mk_row("lh3/seqtk", "Toolkit for processing sequences in FASTA/Q formats", 20, 0, 3, taxonomy.SOURCE_BIT["org"], []),
                mk_row("sindresorhus/awesome", "Awesome lists about all kinds of interesting topics", 350000, 0, 0, awesome_mask, ["lists"]),
                mk_row("ollama/ollama", "Get up and running with Llama, DeepSeek, Qwen", 180000, 1, 2, awesome_mask, ["llm"]),
                mk_row("electron/electron", "Build cross-platform desktop apps with JavaScript, HTML, and CSS", 115000, 2, 1, topic_mask, ["electron", "desktop"]),
                mk_row("biomejs/biome", "A toolchain for web projects, aimed to provide functionalities to maintain them", 20000, 0, 1, topic_mask, ["biome", "formatter"]),
            ]
            (public_dir / "meta.json").write_text(
                json.dumps(
                    {
                        "v": 2,
                        "platforms": taxonomy.PLATFORMS,
                        "domains": taxonomy.DOMAINS,
                        "languages": langs,
                        "licenses": lics,
                        "sources": taxonomy.SOURCES,
                    }
                ),
                encoding="utf-8",
            )
            (public_dir / "repos.json").write_text(json.dumps({"v": 2, "fields": map_mod.V2_FIELDS, "rows": rows}), encoding="utf-8")

            # Add external connectors + install_cmd enrichment + cross-platform DOI & homepage duplicates
            (cache_dir / "ext_pkg_installs.json").write_text(
                json.dumps({"scverse/scanpy": "pip install scanpy"}),
                encoding="utf-8",
            )
            (cache_dir / "ext_ecosystems.json").write_text(
                json.dumps([
                    {
                        "id": "pypi:pysam",
                        "full_name": "PyPI:pysam",
                        "platform": "conda-pypi",
                        "source": "pypi",
                        "url": "https://pypi.org/project/pysam/",
                        "github_url": "",
                        "description": "Python wrapper for htslib to read SAM/BAM/VCF sequencing alignment files.",
                        "language": "python",
                        "license": "apache 2.0",
                        "topics": ["bioinformatics", "genomics"],
                        "homepage": "https://pysam.readthedocs.io",
                        "install_cmd": "pip install pysam",
                        "is_peer_reviewed": True,
                    },
                    {
                        "id": "pypi:scanpy",
                        "full_name": "PyPI:scanpy",
                        "platform": "conda-pypi",
                        "source": "pypi",
                        "url": "https://pypi.org/project/scanpy/",
                        "github_url": "https://github.com/scverse/scanpy",
                        "description": "Scanpy single-cell toolkit",
                        "install_cmd": "pip install scanpy",
                        "topics": ["single-cell"],
                    },
                ]),
                encoding="utf-8",
            )
            # Duplicate tool across Zenodo DOI + Academic Homepage
            (cache_dir / "ext_forges_pkgs.json").write_text(
                json.dumps([
                    {
                        "id": "gitlab:custom/seqtool",
                        "full_name": "gitlab:custom/seqtool",
                        "platform": "gitlab",
                        "source": "gitlab",
                        "url": "https://gitlab.com/custom/seqtool",
                        "description": "Genome assembly polishing tool for long sequencing reads with DOI 10.1093/bioinformatics/btz001",
                        "language": "FORTRAN",
                        "license": "BSD-3-Clause",
                        "homepage": "https://seqtool-bio.org/docs",
                        "topics": ["bioinformatics", "genome-assembly"],
                    }
                ]),
                encoding="utf-8",
            )
            (cache_dir / "ext_science_ai.json").write_text(
                json.dumps([
                    {
                        "id": "zenodo:999999",
                        "full_name": "zenodo:seqtool-archive",
                        "platform": "zenodo",
                        "source": "zenodo",
                        "url": "https://doi.org/10.1093/bioinformatics/btz001",
                        "description": "Archived artifact for SeqTool genome assembly polishing of nanopore reads",
                        "topics": ["bioinformatics"],
                        "homepage": "http://invalid space url",
                        "license": "CC-BY",
                    }
                ]),
                encoding="utf-8",
            )

            with (
                mock.patch.object(map_mod, "DATA_DIR", data_dir),
                mock.patch.object(map_mod, "STATE_DIR", state_dir),
                mock.patch.object(map_mod, "PUBLIC_DATA_DIR", public_dir),
                mock.patch.object(map_mod, "CACHE_DIR", cache_dir),
            ):
                map_mod.merge_all_platforms(mode="weekly", reclassify=True)

            out_meta = json.loads((public_dir / "meta.json").read_text(encoding="utf-8"))
            out_repos = json.loads((public_dir / "repos.json").read_text(encoding="utf-8"))
            qreport = json.loads((state_dir / "quality_report.json").read_text(encoding="utf-8"))

            names = {r[0] for r in out_repos["rows"]}
            self.assertIn("scverse/scanpy", names)
            self.assertIn("lh3/seqtk", names)
            self.assertIn("academic:BLAST+", names)
            self.assertIn("PyPI:pysam", names)

            # All 4 injected leaks purged!
            for leak in ("sindresorhus/awesome", "ollama/ollama", "electron/electron", "biomejs/biome"):
                self.assertNotIn(leak, names)

            # DOI dedup merged gitlab:custom/seqtool and zenodo:seqtool-archive into 1 row with both sources
            mole_rows = [r for r in out_repos["rows"] if "seqtool" in r[0].lower()]
            self.assertEqual(len(mole_rows), 1)
            src_mask = int(mole_rows[0][12])
            self.assertTrue(bool(src_mask & taxonomy.SOURCE_BIT["gitlab"]))
            self.assertTrue(bool(src_mask & taxonomy.SOURCE_BIT["zenodo"]))

            # Canonical license & language checks + scanpy enriched with pypi install_cmd
            lic_names = [x["name"] for x in out_meta["licenses"]]
            self.assertEqual(len(lic_names), len({x.lower() for x in lic_names}), f"Duplicate license case: {lic_names}")
            lang_names = [x["name"] for x in out_meta["languages"]]
            self.assertNotIn("FORTRAN", lang_names)
            self.assertIn("Fortran", lang_names)

            scanpy_row = next(r for r in out_repos["rows"] if r[0] == "scverse/scanpy")
            self.assertEqual(scanpy_row[20], "pip install scanpy")

            self.assertEqual(qreport["github_purged_count"], 4)
            self.assertEqual(qreport["hygiene"]["malformed_homepage_count"], 0)


if __name__ == "__main__":
    unittest.main()


class OwnerFloodCapTests(unittest.TestCase):
    def test_caps_prolific_low_star_owner_but_spares_orgs_seeds_and_starred_repos(self) -> None:
        recs: dict = {}
        for i in range(40):
            recs[f"farm/repo{i:02d}"] = {"stars": 0, "pushed_days": i}
        recs["farm/popular"] = {"stars": 50, "pushed_days": 900}
        recs["farm/seeded"] = {"stars": 0, "pushed_days": 900}
        for i in range(40):
            recs[f"cern/pkg{i:02d}"] = {"stars": 0, "pushed_days": i}

        kept, dropped = map_mod.cap_owner_floods(recs, {"cern"}, {"farm/seeded"})

        farm_low = [k for k in kept if k.startswith("farm/repo")]
        self.assertEqual(len(farm_low), map_mod.OWNER_FLOOD_CAP)
        self.assertIn("farm/repo00", kept)  # most recently pushed survive
        self.assertNotIn("farm/repo39", kept)
        self.assertIn("farm/popular", kept)
        self.assertIn("farm/seeded", kept)
        self.assertEqual(sum(k.startswith("cern/") for k in kept), 40)
        self.assertEqual(len(dropped), 40 - map_mod.OWNER_FLOOD_CAP)


class SpuriousGoModuleTests(unittest.TestCase):
    def test_go_proxy_entries_kept_only_for_go_repos(self) -> None:
        from merge_all_platforms import is_spurious_go_module

        self.assertTrue(is_spurious_go_module({"id": "go:github.com/scverse/scanpy", "language": "Python"}))
        self.assertFalse(is_spurious_go_module({"id": "go:github.com/foo/bar", "language": "Go"}))
        self.assertFalse(is_spurious_go_module({"id": "go:github.com/foo/bar", "language": ""}))
        self.assertFalse(is_spurious_go_module({"id": "pypi:scanpy", "language": "Python"}))
