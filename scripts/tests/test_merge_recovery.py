import json
import shutil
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


class WeeklyRecoveryTests(unittest.TestCase):
    """A weekly merge restores last week's GitHub rows the crawl did not output, but not the ones it rejected."""

    def test_rows_the_crawl_rejected_are_not_restored(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data_dir, public_dir, cache_dir = root / "data", root / "public" / "data", root / ".cache"
            state_dir = data_dir / "state"
            for d in (data_dir, state_dir, public_dir, cache_dir):
                d.mkdir(parents=True, exist_ok=True)
            (data_dir / "sources_config.json").write_text(json.dumps({"bio_orgs": ["lh3"]}), encoding="utf-8")
            (data_dir / "seeds.json").write_text("[]", encoding="utf-8")
            (data_dir / "non_github_seeds.json").write_text("[]", encoding="utf-8")

            dom = taxonomy.DOMAIN_INDEX["genomics-sequence"]

            def row(slug, desc, stars, mask, topics):
                return [slug, desc, stars, 1, 0, 0, 5, "2020-01-01", 0, dom, 1 << dom, [], mask, topics, "", "", 0, 50.0, 0, "", ""]

            meta = {"v": 2, "platforms": taxonomy.PLATFORMS, "domains": taxonomy.DOMAINS,
                    "languages": [{"name": "C", "count": 3}], "licenses": [{"name": "MIT", "count": 3}],
                    "sources": taxonomy.SOURCES}
            seqtk = row("lh3/seqtk", "Toolkit for processing sequences in FASTA/Q formats", 1500,
                        taxonomy.SOURCE_BIT["org"], ["fastq"])
            minimap = row("lh3/minimap2", "A versatile pairwise aligner for genomic and spliced nucleotide sequences", 2000,
                          taxonomy.SOURCE_BIT["org"], ["bioinformatics"])
            tqdm = row("tqdm/tqdm", "A Fast, Extensible Progress Bar for Python and CLI", 31000,
                       taxonomy.SOURCE_BIT["bioconda"], ["progressbar", "bioconda", "bioinformatics"])
            # Last week's catalog held all three
            (cache_dir / "prev_public_meta.json").write_text(json.dumps(meta), encoding="utf-8")
            (cache_dir / "prev_public_repos.json").write_text(
                json.dumps({"v": 2, "fields": map_mod.V2_FIELDS, "rows": [seqtk, minimap, tqdm]}), encoding="utf-8")
            # This week's crawl output only seqtk; it rejected tqdm and never reached minimap2
            (public_dir / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
            (public_dir / "repos.json").write_text(
                json.dumps({"v": 2, "fields": map_mod.V2_FIELDS, "rows": [seqtk]}), encoding="utf-8")
            (cache_dir / "github_rejected.json").write_text(json.dumps({"tqdm/tqdm": "weak_bio_evidence"}), encoding="utf-8")

            with (
                mock.patch.object(map_mod, "DATA_DIR", data_dir),
                mock.patch.object(map_mod, "STATE_DIR", state_dir),
                mock.patch.object(map_mod, "PUBLIC_DATA_DIR", public_dir),
                mock.patch.object(map_mod, "CACHE_DIR", cache_dir),
            ):
                map_mod.merge_all_platforms(mode="weekly", reclassify=False)

            names = {r[0] for r in json.loads((public_dir / "repos.json").read_text(encoding="utf-8"))["rows"]}
            self.assertIn("lh3/seqtk", names)
            self.assertIn("lh3/minimap2", names)
            self.assertNotIn("tqdm/tqdm", names)


if __name__ == "__main__":
    unittest.main()
