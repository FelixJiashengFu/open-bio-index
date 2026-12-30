import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import crawl_science_ai as csa  # noqa: E402


def _bt(bt_id, cites, homepage="", types=("Command-line tool",), doi="10.1/x"):
    return {
        "biotoolsID": bt_id, "name": bt_id, "description": f"{bt_id} aligns sequencing reads.",
        "homepage": homepage, "toolType": list(types),
        "topic": [{"term": "Sequence analysis"}],
        "function": [{"operation": [{"term": "Read mapping"}]}],
        "publication": [{"doi": doi, "metadata": {"citationCount": cites}}] if cites else [],
        "language": ["C"], "license": "MIT", "version": ["2.1"],
        "additionDate": "2015-01-01T00:00:00Z", "lastUpdate": "2024-05-01T00:00:00Z",
    }


class CrawlScienceTests(unittest.TestCase):
    def test_biotools_keeps_cited_or_coded_tools_and_drops_data_portals(self):
        page = {"list": [
            _bt("bwa", 3000, homepage="https://github.com/lh3/bwa"),
            _bt("uncited-no-code", 0),
            _bt("uncited-with-code", 0, homepage="https://github.com/acme/tool"),
            _bt("someportal", 0, homepage="https://portal.example.org", types=("Database portal",)),
        ], "next": None}
        with mock.patch.object(csa, "http_get_json", return_value=page):
            recs = {r["full_name"]: r for r in csa.crawl_biotools("weekly")}
        self.assertEqual(set(recs), {"biotools:bwa", "biotools:uncited-with-code"})
        bwa = recs["biotools:bwa"]
        self.assertEqual(bwa["platform"], "biotools")
        self.assertEqual(bwa["stars"], 3000)  # citations stored in the stars column
        self.assertIn("lh3/bwa", bwa["github_url"])
        self.assertTrue(bwa["is_peer_reviewed"])

    def test_nfcore_pipelines_link_github_and_latest_release(self):
        d = {"remote_workflows": [{
            "name": "rnaseq", "description": "RNA sequencing analysis pipeline", "stargazers_count": 900,
            "topics": ["rna-seq"], "archived": False,
            "releases": [{"tag_name": "3.12.0", "published_at": "2023-01-01"},
                         {"tag_name": "3.14.0", "published_at": "2024-01-01"},
                         {"tag_name": "dev", "published_at": "2025-01-01"}],
        }]}
        with mock.patch.object(csa, "http_get_json", return_value=d):
            (rec,) = csa.crawl_nfcore("full")
        self.assertEqual(rec["full_name"], "nf-core/rnaseq")
        self.assertEqual(rec["github_url"], "https://github.com/nf-core/rnaseq")
        self.assertEqual(rec["release_tag"], "3.14.0")
        self.assertIn("-r 3.14.0", rec["install_cmd"])
        self.assertFalse(rec["is_archived"])

    def test_galaxy_dedupes_wrappers_and_applies_install_floor(self):
        items = [
            {"name": "fastqc", "owner": "devteam", "times_downloaded": 9000, "description": "Read QC reports"},
            {"name": "fastqc", "owner": "someone", "times_downloaded": 300, "description": "Read QC reports"},
            {"name": "tiny", "owner": "x", "times_downloaded": 10, "description": "Barely used tool"},
            {"name": "package_zlib_1_2", "owner": "iuc", "times_downloaded": 99999, "description": "Dependency package"},
        ]
        with mock.patch.object(csa, "http_get_json", return_value=items):
            recs = csa.crawl_galaxy("full")
        self.assertEqual([r["full_name"] for r in recs], ["galaxy:devteam/fastqc"])
        self.assertEqual(recs[0]["downloads"], 9000)

    def test_wrapper_monorepos_never_become_github_links(self):
        self.assertEqual(csa._safe_gh("https://github.com/galaxyproject/tools-iuc/tree/main/tools/bwa"), "")
        self.assertIn("lh3/bwa", csa._safe_gh("https://github.com/lh3/bwa"))

    def test_europepmc_requires_software_signal_and_reads_citations(self):
        d = {"resultList": {"result": [
            {"title": "FastTool: a fast aligner.", "abstractText": "We present a tool. Availability: https://github.com/acme/fasttool.",
             "pmid": "1", "doi": "10.1/ft", "citedByCount": 42, "firstPublicationDate": "2020-02-02"},
            {"title": "A cohort study of diet", "abstractText": "We studied 300 patients over ten years.",
             "pmid": "2", "doi": "10.1/cs", "citedByCount": 500},
        ]}, "nextCursorMark": "*"}
        with mock.patch.object(csa, "EPMC_JOURNALS", [("Bioinformatics", ["1367-4803"], False)]), \
             mock.patch.object(csa, "http_get_json", return_value=d):
            recs = csa.crawl_europepmc("weekly")
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["platform"], "journals")
        self.assertEqual(r["stars"], 42)
        self.assertIn("acme/fasttool", r["github_url"])
        self.assertTrue(r["is_peer_reviewed"])

    def test_huggingface_drops_quantized_chat_reuploads(self):
        items = [
            {"id": "facebook/esm2_t33_650M_UR50D", "downloads": 500000, "likes": 50, "tags": ["protein", "fill-mask"]},
            {"id": "someone/BioMistral-7B-GGUF", "downloads": 9000, "likes": 20, "tags": ["gguf", "medical"]},
        ]
        with mock.patch.object(csa, "HF_QUERIES", ["protein"]), mock.patch.object(csa, "http_get_json", return_value=items):
            recs = csa.crawl_huggingface("weekly")
        names = {r["full_name"] for r in recs}
        self.assertIn("hf:facebook/esm2_t33_650M_UR50D", names)
        self.assertNotIn("hf:someone/BioMistral-7B-GGUF", names)

    def test_biology_term_filter(self):
        self.assertTrue(csa.is_bio("Phylogenetic tree inference from aligned sequences"))
        self.assertTrue(csa.is_bio("single-cell RNA-seq clustering"))
        self.assertFalse(csa.is_bio("Finite-element solver for elasticity"))
        self.assertFalse(csa.is_bio("Web framework for building REST APIs"))

    def test_europepmc_retries_failed_journals_then_gives_up_loudly(self):
        calls = []

        def flaky(mode, journal, out):
            calls.append(journal[0])
            if journal[0] == csa.EPMC_JOURNALS[0][0] and calls.count(journal[0]) == 1:
                return False  # first journal answers 503 once, then recovers
            out[journal[0]] = {"id": journal[0]}
            return True

        with mock.patch.object(csa, "_epmc_journal", side_effect=flaky), mock.patch.object(csa, "EPMC_RETRY_WAIT_S", 0):
            recs = csa.crawl_europepmc("weekly")
        self.assertEqual(len(recs), len(csa.EPMC_JOURNALS))
        self.assertEqual(calls.count(csa.EPMC_JOURNALS[0][0]), 2)

        with mock.patch.object(csa, "_epmc_journal", return_value=False), mock.patch.object(csa, "EPMC_RETRY_WAIT_S", 0):
            with self.assertRaises(RuntimeError):
                csa.crawl_europepmc("weekly")

    def test_workflowhub_concurrent_preserves_order_and_skips_failures(self):
        def fake_get_json(url, **kwargs):
            if url.endswith("/workflows.json"):
                return {"data": [{"id": "10"}, {"id": "30"}, {"id": "20"}]}
            if url.endswith("/workflows/20.json"):
                raise RuntimeError("transient error")
            wid = url.rsplit("/", 1)[-1].split(".")[0]
            return {
                "data": {
                    "attributes": {
                        "title": f"Workflow {wid}",
                        "description": f"Reproducible bioinformatics workflow number {wid} for sequencing.",
                        "workflow_class": {"title": "Nextflow"},
                        "tags": ["rna-seq"],
                        "license": "MIT",
                    }
                }
            }

        with mock.patch.object(csa, "http_get_json", side_effect=fake_get_json):
            recs = csa.crawl_workflowhub("weekly")
        self.assertEqual([r["id"] for r in recs], ["workflowhub:30", "workflowhub:10"])


if __name__ == "__main__":
    unittest.main()
