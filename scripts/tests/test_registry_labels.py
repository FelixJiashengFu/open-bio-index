import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import merge_all_platforms as m  # noqa: E402
from crawl_github_bio import SOURCE_BIT  # noqa: E402


class RegistryLabelTests(unittest.TestCase):
    def test_folded_pair_is_removed_from_github_topics(self):
        self.assertEqual(
            m.strip_registry_labels(["progressbar", "cli", "bioconda", "bioinformatics"], is_github=True),
            ["progressbar", "cli"],
        )

    def test_own_bioinformatics_topic_is_kept(self):
        self.assertEqual(
            m.strip_registry_labels(["bioinformatics", "fastq", "bioconda"], is_github=True),
            ["bioinformatics", "fastq"],
        )

    def test_non_github_records_keep_their_labels(self):
        self.assertEqual(
            m.strip_registry_labels(["bioconda", "bioinformatics"], is_github=False),
            ["bioconda", "bioinformatics"],
        )

    def test_recovered_general_library_is_rejected(self):
        rec = {
            "full_name": "tqdm/tqdm",
            "desc": "A Fast, Extensible Progress Bar for Python and CLI",
            "stars": 31000,
            "topics": ["progressbar", "progress-bar", "cli", "bioconda", "bioinformatics"],
            "src_mask": SOURCE_BIT["bioconda"],
            "pushed_days": 10,
            "created_date": "2015-06-03",
        }
        ok, reason, _ = m._reclassify_existing_record(
            rec, is_github=True, now=datetime.now(timezone.utc), bio_orgs=set()
        )
        self.assertFalse(ok, reason)


if __name__ == "__main__":
    unittest.main()
