import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import crawl_ecosystems_ext as eco  # noqa: E402


def _pkg(name, ecosystem, **kw):
    base = {
        "name": name, "ecosystem": ecosystem, "description": "", "homepage": "", "repository_url": "",
        "keywords_array": [], "registry_url": f"https://{ecosystem}.example/{name}", "downloads": 0,
        "dependent_repos_count": 0, "latest_release_number": "1.0", "repo_metadata": {},
    }
    base.update(kw)
    return base


class CrawlEcosystemsTests(unittest.TestCase):
    def test_ecosystems_keyword_index_maps_registries_and_filters_noise(self):
        page = {"name": "genomics", "packages": [
            _pkg("pysam", "pypi", description="Python interface to SAMtools and htslib", repository_url="https://github.com/pysam-developers/pysam",
                 downloads=900000, keywords_array=["bam", "htslib"],
                 repo_metadata={"stargazers_count": 260, "forks_count": 80, "language": "Python"}),
            _pkg("BioSequences", "julia", description="Biological sequences for Julia", repository_url="https://github.com/BioJulia/BioSequences.jl"),
            _pkg("placeholder", "pypi"),
            _pkg("wp-genomics-theme", "npm", description="WordPress theme", downloads=500),
            _pkg("some-hf-model", "huggingface", description="model", downloads=999),
        ]}

        def fake_json(url, **kw):
            return page if "keywords/genomics?" in url and "page=1" in url else {"packages": []}

        with mock.patch.object(eco, "ECOSYSTEM_KEYWORDS", ["genomics"]), \
             mock.patch.object(eco, "http_get_json", side_effect=fake_json):
            recs = eco.crawl_ecosystems("weekly")
        by_id = {r["id"]: r for r in recs}
        self.assertIn("pypi:pysam", by_id)
        self.assertIn("julia:biosequences", by_id)
        self.assertNotIn("pypi:placeholder", by_id)
        self.assertNotIn("npm:wp-genomics-theme", by_id)
        self.assertFalse(any(r["id"].startswith("huggingface:") for r in recs))
        up = by_id["pypi:pysam"]
        self.assertEqual(up["platform"], "conda-pypi")
        self.assertEqual(up["source"], "pypi")
        self.assertEqual(up["github_url"], "https://github.com/pysam-developers/pysam")
        self.assertEqual(up["install_cmd"], "pip install pysam")
        self.assertEqual(by_id["julia:biosequences"]["platform"], "julia-matlab")

    def test_spack_filter_keeps_biology_codes_only(self):
        pkgs = [
            {"name": "samtools", "description": "Tools for manipulating next-generation sequencing data in SAM/BAM format."},
            {"name": "iq-tree", "description": "Efficient phylogenomic software by maximum likelihood."},
            {"name": "zlib", "description": "A free, general-purpose, legally unencumbered lossless data-compression library."},
            {"name": "py-requests", "description": "Python HTTP for Humans, with a spin on sessions."},
        ]
        with mock.patch.object(eco, "http_get_json", return_value=pkgs):
            recs = eco.crawl_spack("full")
        names = {r["full_name"] for r in recs}
        self.assertEqual(names, {"spack:samtools", "spack:iq-tree"})
        self.assertTrue(all(r["install_cmd"].startswith("spack install ") for r in recs))

    def test_debian_blend_task_page_parsing(self):
        html = (
            '<table class="project" summary="samtools">'
            '<div class="pkgdesc"><div>Processing sequence alignments in SAM and BAM formats</div></div>'
            '<span><a href="https://www.htslib.org">Homepage</a></span>'
            '<td colspan="2" class="project-description"><span>Utilities for manipulating alignments in the SAM format.</span>'
            '<div class="published">Please cite</div></td></table></td>'
        )
        with mock.patch.object(eco, "DEBIAN_TASKS", [("med", "bio")]), \
             mock.patch.object(eco, "http_get_text", return_value=html):
            recs = eco.crawl_debian("full")
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["id"], "debian:samtools")
        self.assertEqual(r["homepage"], "https://www.htslib.org")
        self.assertIn("SAM format", r["description"])
        self.assertEqual(r["install_cmd"], "sudo apt install samtools")

    def test_matlab_connector_fails_fast_when_api_is_down(self):
        with mock.patch.object(eco, "http_get_json", side_effect=RuntimeError("HTTP 500")):
            with self.assertRaises(RuntimeError):
                eco.crawl_matlab("full")


if __name__ == "__main__":
    unittest.main()
