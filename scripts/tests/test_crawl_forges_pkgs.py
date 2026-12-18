import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import crawl_forges_pkgs as cfp  # noqa: E402


class CrawlForgesTests(unittest.TestCase):
    def test_gitlab_record_prefixes_host_and_skips_forks(self):
        proj = {"path_with_namespace": "lhcb/Moore", "description": "LHCb High Level Trigger application",
                "web_url": "https://gitlab.cern.ch/lhcb/Moore", "star_count": 12, "forks_count": 40,
                "topics": ["trigger"], "created_at": "2015-01-01T00:00:00Z", "last_activity_at": "2026-12-01T00:00:00Z",
                "http_url_to_repo": "https://gitlab.cern.ch/lhcb/Moore.git"}
        rec = cfp._gitlab_record(proj, "gitlab.cern.ch", label="CERN")
        self.assertEqual(rec["id"], "gitlab.cern.ch:lhcb/moore")
        self.assertEqual(rec["full_name"], "gitlab.cern.ch:lhcb/Moore")
        self.assertEqual(rec["platform"], "gitlab")
        self.assertIn("cern", rec["topics"])
        self.assertEqual(rec["install_cmd"], "git clone https://gitlab.cern.ch/lhcb/Moore.git")
        self.assertIsNone(cfp._gitlab_record({**proj, "forked_from_project": {"id": 1}}, "gitlab.cern.ch"))
        com = cfp._gitlab_record({**proj, "path_with_namespace": "QEF/q-e", "web_url": "https://gitlab.com/QEF/q-e"}, "gitlab.com")
        self.assertEqual(com["full_name"], "gitlab:QEF/q-e")

    def test_gitlab_com_filters_unstarred_and_traps(self):
        page = [
            {"path_with_namespace": "sbt/miniasm", "description": "Long-read genome assembler", "star_count": 300, "forks_count": 200},
            {"path_with_namespace": "me/empty", "description": "scratch", "star_count": 0, "forks_count": 0},
            {"path_with_namespace": "x/the-genome-ad-list", "description": "Genome Ad-List ad blocking", "star_count": 5, "forks_count": 1},
        ]
        with mock.patch.object(cfp, "GITLAB_COM_TOPICS", ["genomics"]), \
             mock.patch.object(cfp, "http_get_json", return_value=page):
            recs = cfp.crawl_gitlab_com("weekly")
        self.assertEqual([r["full_name"] for r in recs], ["gitlab:sbt/miniasm"])

    def test_sourceforge_directory_parsing(self):
        block = (
            '<li itemprop="itemListElement" class="project-oss  ">'
            '<a href="/projects/mothur/" class="result-heading-title"><h3>Mothur</h3></a>'
            '<p class="subtitle">Microbial community analysis</p>'
            '<div class="description">Mothur analyzes 16S rRNA amplicon sequences from microbial communities.</div>'
            '<span class="count">1,234 weekly downloads</span>'
            '</li>'
        )
        with mock.patch.object(cfp, "SOURCEFORGE_DIRS", {"bioinformatics": 1}), \
             mock.patch.object(cfp, "http_get_text", return_value=f"<ul>{block}</ul>"):
            recs = cfp.crawl_sourceforge("full")
        self.assertEqual(recs[0]["id"], "sf:mothur")
        self.assertEqual(recs[0]["platform"], "sourceforge")
        self.assertEqual(recs[0]["full_name"], "sf:Mothur")
        self.assertEqual(recs[0]["downloads"], 1234)
        self.assertIn("16S rRNA", recs[0]["description"])


if __name__ == "__main__":
    unittest.main()
