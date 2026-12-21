#!/usr/bin/env python3
"""
OpenBioIndex — Package Ecosystems Crawler.

Writes normalized records to `.cache/ext_ecosystems.json` (Python 3.12 stdlib only).

Sources:
  1. ecosyste.ms cross-registry keyword index (PyPI, conda-forge, CRAN, npm, crates.io,
     Julia, Go, Maven, ...) for ~60 biology keywords             platform=conda-pypi / julia-matlab
  2. Bioconda channel (channeldata.json: every recipe, with summary)  platform=conda-pypi source=bioconda
  3. Spack package index (HPC bioinformatics codes)                platform=conda-pypi   source=spack
  4. Debian Med blend task pages (bio, NGS, phylogeny, imaging...)  platform=conda-pypi   source=debian
  5. MATLAB Central File Exchange (community search API)           platform=julia-matlab source=matlab
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ext_common import (  # noqa: E402
    CACHE_DIR,
    GENERIC_TRAP_RE,
    clean_html,
    extract_github_url,
    http_get_json,
    http_get_text,
    make_record,
    run_connectors,
)
from normalizers import sanitize_install_cmd  # noqa: E402

DEFAULT_OUT = CACHE_DIR / "ext_ecosystems.json"

ECOSYSTEM_KEYWORDS = [
    "bioinformatics", "computational-biology", "genomics", "genome", "sequencing", "ngs", "rna-seq",
    "single-cell", "scrna-seq", "transcriptomics", "proteomics", "metabolomics", "mass-spectrometry",
    "metagenomics", "microbiome", "phylogenetics", "phylogeny", "population-genetics", "evolution",
    "bioimage-analysis", "microscopy", "neuroscience", "neuroimaging", "electrophysiology", "eeg",
    "systems-biology", "synthetic-biology", "sbml", "biology", "molecular-biology", "biostatistics",
    "epidemiology", "ecology", "biodiversity", "protein", "protein-structure", "structural-biology",
    "alphafold", "dna", "rna", "crispr", "variant-calling", "vcf", "bam", "fastq", "fasta",
    "gwas", "genetics", "immunology", "cancer-genomics", "spatial-transcriptomics", "cryo-em",
    "flow-cytometry", "nextflow", "snakemake", "galaxy", "bioconductor", "biopython", "biojulia",
    "medical-imaging", "dicom", "pathology", "virology", "bacteria", "plant-biology",
]

# ecosyste.ms ecosystem → (platform, source, install template)
ECOSYSTEM_MAP: dict[str, tuple[str, str, str]] = {
    "pypi": ("conda-pypi", "pypi", "pip install {name}"),
    "conda": ("conda-pypi", "pypi", "conda install -c conda-forge {name}"),
    "cran": ("bioconductor", "cran", "install.packages(\"{name}\")"),
    "npm": ("conda-pypi", "npm", "npm install {name}"),
    "cargo": ("conda-pypi", "crates", "cargo add {name}"),
    "julia": ("julia-matlab", "julia", "] add {name}"),
    "go": ("conda-pypi", "pypi", "go get {name}"),
    "maven": ("conda-pypi", "pypi", ""),
    "nuget": ("conda-pypi", "pypi", "dotnet add package {name}"),
    "rubygems": ("conda-pypi", "pypi", "gem install {name}"),
    "hackage": ("conda-pypi", "pypi", "cabal install {name}"),
    "spack": ("conda-pypi", "spack", "spack install {name}"),
    "debian": ("conda-pypi", "debian", "sudo apt install {name}"),
}


def crawl_ecosystems(mode: str) -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    pages = 2 if mode == "weekly" else 10
    for kw in ECOSYSTEM_KEYWORDS:
        for page in range(1, pages + 1):
            url = f"https://packages.ecosyste.ms/api/v1/keywords/{urllib.parse.quote(kw)}?per_page=100&page={page}"
            try:
                d = http_get_json(url, min_interval=0.35, timeout=60)
            except Exception:
                break
            pkgs = (d or {}).get("packages") or []
            if not pkgs:
                break
            for p in pkgs:
                eco = str(p.get("ecosystem") or "").lower()
                if eco not in ECOSYSTEM_MAP:
                    continue
                platform, source, tmpl = ECOSYSTEM_MAP[eco]
                name = str(p.get("name") or "").strip()
                if not name:
                    continue
                key = f"{eco}:{name.lower()}"
                if key in out:
                    continue
                desc = clean_html(p.get("description"), 400)
                kws = [k for k in (p.get("keywords_array") or []) if isinstance(k, str)]
                if GENERIC_TRAP_RE.search(f"{name} {desc} {' '.join(kws)}"):
                    continue
                repo_meta = p.get("repo_metadata") or {}
                # The Go module proxy lists any fetched GitHub repo; keep only repos written in Go
                repo_lang = str(repo_meta.get("language") or "").strip().lower()
                if eco == "go" and repo_lang and repo_lang != "go":
                    continue
                downloads = int(p.get("downloads") or 0)
                deps = int(p.get("dependent_repos_count") or 0) + int(p.get("dependent_packages_count") or 0)
                stars = int(repo_meta.get("stargazers_count") or 0)
                # Skip abandoned placeholder uploads: no description, no users, no repository
                if not desc and not stars and downloads < 100 and not deps:
                    continue
                repo_url = str(p.get("repository_url") or "")
                out[key] = make_record(
                    rec_id=key,
                    full_name=f"{eco}:{name}",
                    platform=platform,
                    source=source,
                    url=str(p.get("registry_url") or repo_url or p.get("homepage") or ""),
                    github_url=extract_github_url(repo_url, p.get("homepage") or ""),
                    description=desc or str(repo_meta.get("description") or ""),
                    stars=stars,
                    forks=int(repo_meta.get("forks_count") or 0),
                    downloads=downloads,
                    language=str(repo_meta.get("language") or ""),
                    license_str=str(p.get("license_expression") or (p.get("normalized_licenses") or [""])[0] or ""),
                    topics=kws[:10] or [kw],
                    homepage=str(p.get("homepage") or ""),
                    release_tag=str(p.get("latest_release_number") or "")[:32],
                    created_at=str(p.get("first_release_published_at") or ""),
                    pushed_at=str(p.get("latest_release_published_at") or repo_meta.get("pushed_at") or ""),
                    install_cmd=sanitize_install_cmd(
                        (p.get("install_command") or tmpl.format(name=name)) if tmpl or p.get("install_command") else ""
                    ),
                )
            if len(pkgs) < 100:
                break
    return list(out.values())


# ---------------------------------------------------------------------------
# Spack
# ---------------------------------------------------------------------------

SPACK_BIO_RE = re.compile(
    r"\b(?:bioinformatic\w*|biolog\w*|genom\w*|genetics?|phylogen\w*|transcriptom\w*|rna|dna|"
    r"proteins?|protein-\w+|peptides?|proteom\w*|metabolom\w*|metagenom\w*|microb\w*|bacteri\w*|viral|"
    r"virus(?:es)?|taxonom\w*|single[- ]cell|neuro\w*|neurons?|microscop\w*|genes|gene expression|"
    r"chromosom\w*|methylation|chip-seq|rna-seq|ortholog\w*|samtools|vcf|fasta|fastq|epidemi\w*|"
    r"ecolog\w*|population genetic\w*|immun\w*|biomolecul\w*|sequencing)\b",
    re.I,
)
# Weaker words count only when two of them appear together ("sequence alignment", "read assembly")
_SPACK_WEAK_RE = re.compile(
    r"\b(?:reads?|aligners?|alignments?|sequences?|assembl(?:y|er|ies)|variants?|cells?|tissues?|hmms?|"
    r"homolog\w*|brain|mri|species|evolution\w*|blast|bam|molecular dynamics)\b",
    re.I,
)


def _spack_is_bio(desc: str) -> bool:
    if SPACK_BIO_RE.search(desc):
        return True
    return len({m.group(0).lower() for m in _SPACK_WEAK_RE.finditer(desc)}) >= 2


_SPACK_GENERIC_PREFIX = ("py-", "r-", "perl-", "lua-", "rust-", "go-", "julia-")
_SPACK_STRONG_RE = re.compile(
    r"bioinformatic|genom|sequenc|phylogen|bioconductor|biopython|proteom|transcript|metagenom|"
    r"single[- ]cell|neuroimag|variant call|read align|\bdna\b|\brna\b",
    re.I,
)


def crawl_spack(mode: str) -> list[dict[str, Any]]:
    pkgs = http_get_json("https://packages.spack.io/data/packages.json", timeout=120)
    out = []
    for p in pkgs or []:
        name = str(p.get("name") or "").strip()
        desc = clean_html(p.get("description"), 400)
        if not name or not desc or not _spack_is_bio(desc) or GENERIC_TRAP_RE.search(desc):
            continue
        # Language-binding wrappers need explicit bioinformatics wording, not just "cell" or "gene"
        if name.startswith(_SPACK_GENERIC_PREFIX) and not _SPACK_STRONG_RE.search(desc):
            continue
        out.append(make_record(
            rec_id=f"spack:{name}",
            full_name=f"spack:{name}",
            platform="conda-pypi",
            source="spack",
            url=f"https://packages.spack.io/package.html?name={urllib.parse.quote(name)}",
            description=desc,
            topics=["spack", "hpc"],
            install_cmd=f"spack install {name}",
        ))
    return out


# ---------------------------------------------------------------------------
# Bioconda
# ---------------------------------------------------------------------------

def crawl_bioconda(mode: str) -> list[dict[str, Any]]:
    """Every Bioconda recipe from the channel's own channeldata.json (one request)."""
    d = http_get_json("https://conda.anaconda.org/bioconda/channeldata.json", timeout=180)
    pkgs = (d or {}).get("packages") or {}
    out = []
    for name, meta in pkgs.items():
        if not isinstance(meta, dict):
            continue
        name = str(name).strip()
        # R and Perl library re-packages duplicate CRAN/Bioconductor and CPAN entries
        if not name or name.startswith(("bioconductor-", "r-", "perl-")):
            continue
        summary = clean_html(meta.get("summary") or "", 260)
        longd = clean_html(meta.get("description") or "", 300)
        desc = summary if (not longd or longd.lower().startswith(summary.lower()[:40])) else f"{summary}. {longd}"
        desc = desc.strip(". ")
        if not desc:
            continue
        home = str(meta.get("home") or "")
        dev = str(meta.get("dev_url") or "")
        ts = meta.get("timestamp")
        pushed = ""
        if isinstance(ts, (int, float)) and ts > 0:
            from datetime import datetime, timezone
            pushed = datetime.fromtimestamp(ts / (1000 if ts > 1e12 else 1), tz=timezone.utc).strftime("%Y-%m-%d")
        out.append(make_record(
            rec_id=f"bioconda:{name.lower()}",
            full_name=f"bioconda:{name}",
            platform="conda-pypi",
            source="bioconda",
            url=f"https://bioconda.github.io/recipes/{name}/README.html",
            github_url=extract_github_url(dev, home),
            description=desc,
            license_str=str(meta.get("license") or ""),
            topics=["bioconda", "bioinformatics"],
            homepage=home or dev,
            release_tag=str(meta.get("version") or ""),
            pushed_at=pushed,
            install_cmd=f"conda install -c bioconda {name}",
        ))
    return out


# ---------------------------------------------------------------------------
# Debian blends
# ---------------------------------------------------------------------------

DEBIAN_TASKS = [
    ("med", "bio"), ("med", "bio-dev"), ("med", "bio-ngs"), ("med", "bio-phylogeny"), ("med", "bio-ml"),
    ("med", "epi"), ("med", "imaging"), ("med", "imaging-dev"), ("med", "laboratory"), ("med", "oncology"),
    ("med", "covid-19"), ("med", "cloud"), ("med", "data"),
    ("science", "biology"), ("science", "neuroscience-cognitive"), ("science", "neuroscience-modeling"),
    ("science", "electrophysiology"),
]
_DEB_DESC_RE = re.compile(r'<div class="pkgdesc">\s*<div>(.*?)</div>', re.S)
_DEB_HOME_RE = re.compile(r'<span><a href="(https?://[^"]+)">')
_DEB_LONG_RE = re.compile(r'<td colspan="2" class="project-description">(.*?)(?:<div class="published">|</td>)', re.S)


def crawl_debian(mode: str) -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for blend, task in DEBIAN_TASKS:
        try:
            page = http_get_text(f"https://blends.debian.org/{blend}/tasks/{task}", accept="text/html", min_interval=0.8)
        except Exception:
            continue
        for chunk in page.split('<table class="project" summary="')[1:]:
            pkg, body = chunk[: chunk.find('"')], chunk
            if not re.fullmatch(r"[a-z0-9.+-]+", pkg) or pkg in out:
                continue
            short = clean_html((_DEB_DESC_RE.search(body) or [None, ""])[1], 200)
            if short.startswith("???"):
                short = ""
            longd = clean_html((_DEB_LONG_RE.search(body) or [None, ""])[1], 320)
            home = (_DEB_HOME_RE.search(body) or [None, ""])[1]
            desc = (short + (". " + longd if longd and longd not in short else "")).strip(". ")
            if not desc:
                continue
            out[pkg] = make_record(
                rec_id=f"debian:{pkg}",
                full_name=f"debian:{pkg}",
                platform="conda-pypi",
                source="debian",
                url=f"https://packages.debian.org/sid/{pkg}",
                github_url=extract_github_url(home),
                description=desc,
                topics=["debian-" + blend, "debian-med" if blend == "med" else "biology", task.replace("-dev", "")],
                homepage=home,
                install_cmd=f"sudo apt install {pkg}",
            )
    return list(out.values())


# ---------------------------------------------------------------------------
# MATLAB File Exchange
# ---------------------------------------------------------------------------

MATLAB_QUERIES = [
    "bioinformatics", "genomics", "sequence alignment", "phylogenetic", "microscopy image analysis",
    "cell segmentation", "cell tracking", "neuroscience", "spike sorting", "eeg", "fmri", "calcium imaging",
    "electrophysiology", "systems biology", "sbml", "metabolic model", "flux balance", "pharmacokinetics",
    "epidemic model", "population dynamics", "ecology", "protein structure", "mass spectrometry", "biomechanics",
    "ecg", "medical image segmentation", "gene expression",
]


def crawl_matlab(mode: str) -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    pages = 1 if mode == "weekly" else 6
    failures = 0
    for q in MATLAB_QUERIES:
        for page in range(1, pages + 1):
            url = (
                "https://api.mathworks.com/community/v1/search?scope=file-exchange&query="
                + urllib.parse.quote(q) + f"&page={page}&count=20"
            )
            try:
                d = http_get_json(url, min_interval=0.8, retries=2)
            except Exception as exc:
                failures += 1
                if failures >= 6 and not out:
                    # API down server-side: fail the connector so the previous snapshot is kept
                    raise RuntimeError(f"MATLAB File Exchange API unavailable ({exc})") from exc
                continue  # the API intermittently 500s on single pages
            items = d.get("items") or []
            for it in items:
                fid = str(it.get("id") or "")
                title = clean_html(it.get("title"), 120)
                if not fid or not title or fid in out:
                    continue
                dl = int(it.get("download_count") or 0)
                rating_n = int(it.get("rating_count") or 0)
                if dl < 150 and rating_n < 3:
                    continue
                desc = clean_html(it.get("description"), 400)
                if GENERIC_TRAP_RE.search(f"{title} {desc}"):
                    continue
                out[fid] = make_record(
                    rec_id=f"matlab:{fid}",
                    full_name=f"MATLAB:{title}",
                    platform="julia-matlab",
                    source="matlab",
                    url=str(it.get("url") or f"https://www.mathworks.com/matlabcentral/fileexchange/{fid}"),
                    description=desc,
                    stars=rating_n,
                    downloads=dl,
                    language="MATLAB",
                    topics=[t for t in (it.get("tags") or []) if isinstance(t, str)][:10],
                    release_tag=str(it.get("version") or ""),
                    created_at=str(it.get("created_date") or ""),
                    pushed_at=str(it.get("updated_date") or ""),
                    install_cmd="Add-On Explorer in MATLAB, or download from File Exchange",
                )
            if not d.get("has_more"):
                break
    return list(out.values())


CONNECTORS = [
    ("ecosystems", crawl_ecosystems),
    ("bioconda", crawl_bioconda),
    ("spack", crawl_spack),
    ("debian", crawl_debian),
    ("matlab", crawl_matlab),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Crawl package ecosystems for OpenBioIndex.")
    parser.add_argument("--mode", choices=["full", "weekly"], default="full")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--sources", type=str, default="", help="Optional comma-separated subset of sources.")
    args = parser.parse_args()
    selected = {s.strip().lower() for s in args.sources.split(",") if s.strip()} or None
    return run_connectors("crawl_ecosystems_ext.py", CONNECTORS, args.mode, args.out, selected)


if __name__ == "__main__":
    sys.exit(main())
