#!/usr/bin/env python3
"""
OpenBioIndex — Life-Science Registries, Workflow Hubs, Archives, AI Hub & Journals Crawler.

Writes normalized records to `.cache/ext_science_ai.json` (Python 3.12 stdlib only).

Sources (10):
  1. bio.tools — ELIXIR registry of bioinformatics tools          platform=biotools     source=biotools
  2. Bioconductor — release software + workflow packages          platform=bioconductor source=bioconductor
  3. CRAN task views: Omics, Phylogenetics, Epidemiology, ...      platform=bioconductor source=cran
  4. Galaxy ToolShed — tool wrappers (installs)                    platform=workflows    source=galaxy
  5. nf-core — community Nextflow pipelines                         platform=workflows    source=nfcore
  6. WorkflowHub — FAIR workflow registry (Snakemake, CWL, ...)    platform=workflows    source=workflowhub
  7. Research Software Directory + Helmholtz RSD (biology subset)  platform=biotools     source=rsd
  8. Zenodo software records (biology queries)                     platform=zenodo       source=zenodo
  9. Hugging Face Hub (biology models & datasets)                  platform=huggingface  source=huggingface
 10. Europe PMC — software papers in bioinformatics journals       platform=journals     source=europepmc

Citation counts (bio.tools publications, Europe PMC citedByCount) are stored in `stars`; the front end
labels them as citations for the `biotools` and `journals` platforms.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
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

DEFAULT_OUT = CACHE_DIR / "ext_science_ai.json"

BIO_TERMS_RE = re.compile(
    r"\b(?:bio\w*|genom\w*|genetic\w*|gene|genes|dna|rna|mrna|sequenc\w*|transcript\w*|protein\w*|proteom\w*|"
    r"metabolom\w*|lipidom\w*|cell|cells|cellular|single[- ]cell|scrna\w*|omics|"
    r"epigen\w*|methylation|chromatin|atac|chip-seq|phylogen\w*|evolution\w*|population genetic\w*|"
    r"microb\w*|metagenom\w*|16s|amplicon|virus|viral|virolog\w*|bacteri\w*|pathogen\w*|antimicrobial|"
    r"ecolog\w*|biodiversity|species|taxonom\w*|organism\w*|plant\w*|animal\w*|ecosystem\w*|"
    r"neuro\w*|brain|eeg|meg|fmri|mri|electrophysiolog\w*|spike sorting|connectom\w*|"
    r"microscop\w*|bioimag\w*|histolog\w*|patholog\w*|cryo-?em|crystallograph\w*|"
    r"enzym\w*|antibod\w*|immun\w*|vaccin\w*|cancer|tumou?r|oncolog\w*|clinical|patient\w*|"
    r"disease\w*|epidemi\w*|gwas|snp\w*|variant\w*|allel\w*|mutation\w*|"
    r"metabolic|pathway\w*|sbml|systems biology|synthetic biology|crispr|"
    r"fastq|bam|vcf|ngs|nanopore|illumina|pacbio|"
    r"molecular dynamics|biomolecul\w*|medical|biomedic\w*|drug\w*|pharmac\w*|"
    r"life science\w*|zoolog\w*|botan\w*|marine|insect\w*|camera trap\w*|bioacoustic\w*)\b",
    re.I,
)


def is_bio(*texts: Any) -> bool:
    return bool(BIO_TERMS_RE.search(" ".join(str(t or "") for t in texts)))


def _first_http(field: str) -> str:
    for tok in re.split(r"[\s,;]+", field or ""):
        if tok.startswith("http"):
            return tok.rstrip(",;.)")
    return ""


# Monorepos that host hundreds of wrappers: never use them as a tool's identity (merge folds by GitHub URL)
_WRAPPER_MONOREPOS = re.compile(
    r"github\.com/(?:galaxyproject/(?:tools-iuc|tools-devteam|galaxy)|bgruening/galaxytools|"
    r"galaxyecology/tools-ecology|galaxyproteomics/tools-galaxyp|peterjc/pico_galaxy|"
    r"genouest/galaxy-tools|artbio/tools-artbio|workflowhub-eu/workflowhub|bioconda/bioconda-recipes|"
    r"nf-core/modules|snakemake/snakemake-wrappers)(?:$|[/#?])",
    re.I,
)


def _safe_gh(*candidates: Any) -> str:
    gh = extract_github_url(*candidates)
    return "" if (gh and _WRAPPER_MONOREPOS.search(gh)) else gh


# ---------------------------------------------------------------------------
# 1. bio.tools
# ---------------------------------------------------------------------------

_CODE_TOOL_TYPES = {"Command-line tool", "Library", "Workflow", "Desktop application", "Suite", "Plug-in", "Script"}


def crawl_biotools(mode: str) -> list[dict[str, Any]]:
    """bio.tools serves 10 tools per page. Full mode walks the registry by citation count (uncited tools
    are only kept when they link a code repository); weekly mode walks the most recent updates."""
    runs = [("lastUpdate", 40)] if mode == "weekly" else [("citationCount", 1400), ("lastUpdate", 120)]
    out: dict[str, dict[str, Any]] = {}
    for sort_key, max_pages in runs:
        uncited_pages = 0
        for page in range(1, max_pages + 1):
            url = f"https://bio.tools/api/t/?format=json&sort={sort_key}&ord=desc&page={page}"
            try:
                data = http_get_json(url, timeout=40, retries=3, min_interval=0.35)
            except Exception as e:
                print(f"  [biotools] {sort_key} page {page} failed: {e}", flush=True)
                if page == 1 and not out:
                    raise
                break
            items = data.get("list") or []
            if not items:
                break
            page_cites = 0
            for item in items:
                bt_id = str(item.get("biotoolsID") or "").strip()
                name = clean_html(item.get("name") or bt_id, 80)
                if not bt_id or not name or bt_id.lower() in out:
                    continue
                desc = clean_html(item.get("description"), 420)
                topic_terms = [str(t.get("term")) for t in (item.get("topic") or []) if isinstance(t, dict) and t.get("term")]
                op_terms: list[str] = []
                for fn in item.get("function") or []:
                    for op in (fn or {}).get("operation") or []:
                        if isinstance(op, dict) and op.get("term"):
                            op_terms.append(str(op["term"]))
                types = {str(t) for t in (item.get("toolType") or [])}
                homepage = str(item.get("homepage") or "").strip()
                link_urls = [str(x.get("url") or "") for x in (item.get("link") or []) if isinstance(x, dict)]
                dl_urls = [str(x.get("url") or "") for x in (item.get("download") or []) if isinstance(x, dict)]
                gh = _safe_gh(homepage, link_urls, dl_urls)
                # Pure data portals are databases, not software
                if "Database portal" in types and not gh and not types & _CODE_TOOL_TYPES:
                    continue
                max_cites, doi = 0, ""
                for pub in item.get("publication") or []:
                    if not isinstance(pub, dict):
                        continue
                    doi = doi or str(pub.get("doi") or "").strip()
                    meta = pub.get("metadata") or {}
                    if isinstance(meta, dict):
                        max_cites = max(max_cites, int(meta.get("citationCount") or 0))
                page_cites += max_cites
                if max_cites == 0 and not gh:
                    continue
                langs = item.get("language") or []
                versions = item.get("version") or []
                doi = doi.removeprefix("https://doi.org/")
                out[bt_id.lower()] = make_record(
                    rec_id=f"biotools:{bt_id.lower()}",
                    full_name=f"biotools:{name}",
                    platform="biotools",
                    source="biotools",
                    url=f"https://bio.tools/{bt_id}",
                    github_url=gh,
                    description=desc or f"{name}: bioinformatics tool registered in bio.tools.",
                    stars=max_cites,
                    language=str(langs[0]) if langs else "",
                    license_str=str(item.get("license") or ""),
                    topics=topic_terms[:6] + op_terms[:3] + ["biotools"],
                    homepage=homepage,
                    release_tag=str(versions[0]) if versions else "",
                    created_at=str(item.get("additionDate") or ""),
                    pushed_at=str(item.get("lastUpdate") or item.get("additionDate") or ""),
                    install_cmd=f"Cite: https://doi.org/{doi}" if doi else "",
                    is_peer_reviewed=bool(doi) and max_cites > 0,
                )
            if sort_key == "citationCount":
                uncited_pages = uncited_pages + 1 if page_cites == 0 else 0
                if uncited_pages >= 25:  # deep in the uncited tail
                    break
            if not data.get("next"):
                break
        print(f"  [biotools] after {sort_key}: {len(out)} tools", flush=True)
    return list(out.values())


# ---------------------------------------------------------------------------
# 2. Bioconductor
# ---------------------------------------------------------------------------

def _parse_dcf(text: str) -> list[dict[str, str]]:
    stanzas: list[dict[str, str]] = []
    cur: dict[str, str] = {}
    last = ""
    for line in text.splitlines():
        if not line.strip():
            if cur:
                stanzas.append(cur)
            cur, last = {}, ""
            continue
        if line[0] in " \t" and last:
            cur[last] += " " + line.strip()
        elif ":" in line:
            k, v = line.split(":", 1)
            last = k.strip()
            cur[last] = v.strip()
    if cur:
        stanzas.append(cur)
    return stanzas


def crawl_bioconductor(mode: str) -> list[dict[str, Any]]:
    repos = [("bioc", "software")]
    if mode == "full":
        repos.append(("workflows", "workflow"))
    scores: dict[str, int] = {}
    try:
        tab = http_get_text("https://bioconductor.org/packages/stats/bioc/bioc_pkg_scores.tab", accept="text/plain")
        for line in tab.splitlines()[1:]:
            parts = line.split("\t")
            if len(parts) >= 2 and parts[1].strip().isdigit():
                scores[parts[0].strip().lower()] = int(parts[1])
    except Exception as e:
        print(f"  [bioconductor] download scores unavailable: {e}", flush=True)
    out: dict[str, dict[str, Any]] = {}
    for repo, kind in repos:
        raw = http_get_text(f"https://bioconductor.org/packages/release/{repo}/VIEWS", accept="text/plain", timeout=90)
        for st in _parse_dcf(raw):
            pkg = (st.get("Package") or "").strip()
            if not pkg or pkg.lower() in out:
                continue
            title = clean_html(st.get("Title"), 180)
            body = clean_html(st.get("Description"), 360)
            desc = f"{title}: {body}" if title and body and title.lower() not in body.lower() else (body or title)
            views = [v.strip() for v in (st.get("biocViews") or "").split(",") if v.strip()]
            url_field = st.get("URL") or ""
            page = f"https://bioconductor.org/packages/{pkg}"
            out[pkg.lower()] = make_record(
                rec_id=f"bioconductor:{pkg.lower()}",
                full_name=f"bioconductor:{pkg}",
                platform="bioconductor",
                source="bioconductor",
                url=page,
                github_url=extract_github_url(url_field, st.get("BugReports") or ""),
                description=desc,
                downloads=scores.get(pkg.lower(), 0),
                language="R",
                license_str=st.get("License") or "",
                topics=[v.lower() for v in views[:8]] + ["bioconductor", f"bioc-{kind}"],
                homepage=_first_http(url_field),
                release_tag=(st.get("Version") or "").strip(),
                pushed_at=st.get("git_last_commit_date") or st.get("Date/Publication") or "",
                install_cmd=f'BiocManager::install("{pkg}")',
                is_peer_reviewed=True,  # every Bioconductor package passes a manual code review
            )
    return list(out.values())


# ---------------------------------------------------------------------------
# 3. CRAN task views
# ---------------------------------------------------------------------------

CRAN_TASK_VIEWS = ["Omics", "Phylogenetics", "Epidemiology", "MedicalImaging", "Tracking", "Pharmacokinetics", "Environmetrics"]
_ECOLOGY_RE = re.compile(r"ecolog|species|biodivers|communit|population|occupancy|abundance|habitat|animal|plant|fish|bird", re.I)


def crawl_cran(mode: str) -> list[dict[str, Any]]:
    pkgs: dict[str, str] = {}
    for view in CRAN_TASK_VIEWS:
        try:
            html = http_get_text(f"https://cran.r-project.org/web/views/{view}.html", accept="text/html", min_interval=0.5)
        except Exception as e:
            print(f"  [cran] task view {view} failed: {e}", flush=True)
            continue
        for m in re.finditer(r'href="\.\./packages/([A-Za-z][A-Za-z0-9.]*)/index\.html"', html):
            pkgs.setdefault(m.group(1), view)
    if not pkgs:
        raise RuntimeError("no CRAN task view reachable")
    names = sorted(pkgs)
    meta: dict[str, Any] = {}
    downloads: dict[str, int] = {}
    for i in range(0, len(names), 50):
        chunk = names[i : i + 50]
        try:
            d = http_get_json("https://crandb.r-pkg.org/-/latest?keys=" + urllib.parse.quote(json.dumps(chunk)), min_interval=0.3)
            if isinstance(d, dict):
                meta.update(d)
        except Exception as e:
            print(f"  [cran] crandb chunk {i} failed: {e}", flush=True)
        try:
            dl = http_get_json("https://cranlogs.r-pkg.org/downloads/total/last-month/" + ",".join(chunk), min_interval=0.3)
            for row in dl if isinstance(dl, list) else []:
                downloads[str(row.get("package"))] = int(row.get("downloads") or 0)
        except Exception:
            pass
    out = []
    for name in names:
        m = meta.get(name)
        if not isinstance(m, dict):
            continue
        title = clean_html(m.get("Title"), 180)
        body = clean_html(m.get("Description"), 360)
        desc = f"{title}: {body}" if title and body and title.lower() not in body.lower() else (body or title)
        view = pkgs[name]
        # Environmetrics is broad: keep only its ecology / biodiversity packages
        if view == "Environmetrics" and not _ECOLOGY_RE.search(desc):
            continue
        url_field = str(m.get("URL") or "")
        out.append(make_record(
            rec_id=f"cran:{name.lower()}",
            full_name=f"cran:{name}",
            platform="bioconductor",
            source="cran",
            url=f"https://cran.r-project.org/package={name}",
            github_url=extract_github_url(url_field, m.get("BugReports") or ""),
            description=desc,
            downloads=downloads.get(name, 0),
            language="R",
            license_str=str(m.get("License") or ""),
            topics=["cran", "r-package", f"ctv-{view.lower()}"],
            homepage=_first_http(url_field),
            release_tag=str(m.get("Version") or ""),
            pushed_at=str(m.get("Date/Publication") or m.get("date") or ""),
            install_cmd=f'install.packages("{name}")',
        ))
    return out


# ---------------------------------------------------------------------------
# 4. Galaxy ToolShed
# ---------------------------------------------------------------------------

def crawl_galaxy(mode: str) -> list[dict[str, Any]]:
    min_installs = 400 if mode == "weekly" else 150
    items = http_get_json("https://toolshed.g2.bx.psu.edu/api/repositories", timeout=240, min_interval=1.0)
    if isinstance(items, dict):
        items = items.get("hits") or items.get("items") or []
    best: dict[str, dict[str, Any]] = {}
    for it in items or []:
        repo = it.get("repository") if isinstance(it.get("repository"), dict) else it
        if repo.get("deleted") or repo.get("deprecated"):
            continue
        rtype = str(repo.get("type") or "unrestricted")
        if rtype not in ("unrestricted", "repository_suite_definition"):
            continue
        name = str(repo.get("name") or "").strip()
        owner = str(repo.get("owner") or repo.get("repo_owner_username") or "").strip()
        installs = int(repo.get("times_downloaded") or 0)
        desc = clean_html(repo.get("description"), 300)
        if not name or not owner or installs < min_installs or len(desc) < 8:
            continue
        if name.startswith("package_"):
            continue
        key = name.lower()
        if key in best and int(best[key]["downloads"]) >= installs:
            continue  # the same wrapper published by several owners: keep the most installed
        homepage = str(repo.get("homepage_url") or "")
        best[key] = make_record(
            rec_id=f"galaxy:{owner.lower()}/{key}",
            full_name=f"galaxy:{owner}/{name}",
            platform="workflows",
            source="galaxy",
            url=f"https://toolshed.g2.bx.psu.edu/view/{owner}/{name}",
            github_url=_safe_gh(homepage),
            description=f"Galaxy tool: {desc}",
            downloads=installs,
            topics=["galaxy", "galaxy-tool"],
            homepage=homepage,
            created_at=str(repo.get("create_time") or ""),
            pushed_at=str(repo.get("update_time") or repo.get("last_updated") or ""),
            install_cmd=f"Install from the Galaxy ToolShed: {owner}/{name}",
        )
    return list(best.values())


# ---------------------------------------------------------------------------
# 5. nf-core
# ---------------------------------------------------------------------------

def crawl_nfcore(mode: str) -> list[dict[str, Any]]:
    d = http_get_json("https://nf-co.re/pipelines.json", timeout=90)
    out = []
    for w in d.get("remote_workflows") or []:
        name = str(w.get("name") or "").strip()
        if not name:
            continue
        rels = [r for r in (w.get("releases") or []) if isinstance(r, dict) and r.get("tag_name") and r.get("tag_name") != "dev"]
        last = max(rels, key=lambda r: str(r.get("published_at") or ""), default={})
        rec = make_record(
            rec_id=f"nfcore:{name.lower()}",
            full_name=f"nf-core/{name}",
            platform="workflows",
            source="nfcore",
            url=f"https://nf-co.re/{name}",
            github_url=f"https://github.com/nf-core/{name}",
            description=clean_html(w.get("description"), 400) or f"nf-core/{name} Nextflow pipeline.",
            stars=int(w.get("stargazers_count") or 0),
            forks=int(w.get("forks_count") or 0),
            language="Nextflow",
            license_str="MIT",
            topics=list(w.get("topics") or [])[:8] + ["nf-core", "nextflow"],
            homepage=f"https://nf-co.re/{name}",
            release_tag=str(last.get("tag_name") or ""),
            created_at=str(w.get("created_at") or ""),
            pushed_at=str(w.get("pushed_at") or last.get("published_at") or ""),
            install_cmd=f"nextflow run nf-core/{name} -profile docker" + (f" -r {last['tag_name']}" if last.get("tag_name") else ""),
            is_peer_reviewed=bool(rels),  # released nf-core pipelines pass community review
        )
        rec["is_archived"] = bool(w.get("archived"))
        out.append(rec)
    return out


# ---------------------------------------------------------------------------
# 6. WorkflowHub
# ---------------------------------------------------------------------------

def _fetch_workflowhub_detail(wid: int) -> dict[str, Any] | None:
    try:
        d = http_get_json(f"https://workflowhub.eu/workflows/{wid}.json", min_interval=0.4, retries=1).get("data") or {}
    except Exception:
        return None
    a = d.get("attributes") or {}
    title = clean_html(a.get("title"), 140)
    desc = clean_html(a.get("description"), 400)
    if not title or len(desc) < 25:
        return None
    wclass = a.get("workflow_class") or {}
    wtype = str(wclass.get("title") or wclass.get("key") or "") if isinstance(wclass, dict) else ""
    src = str(a.get("source_link_url") or "")
    return make_record(
        rec_id=f"workflowhub:{wid}",
        full_name=f"workflowhub:{title}",
        platform="workflows",
        source="workflowhub",
        url=f"https://workflowhub.eu/workflows/{wid}",
        github_url=_safe_gh(src),
        description=desc,
        language=wtype,
        license_str=str(a.get("license") or ""),
        topics=[str(t) for t in (a.get("tags") or [])][:8] + ["workflowhub"] + ([wtype.lower()] if wtype else []),
        homepage=src,
        release_tag=str(a.get("latest_version") or ""),
        created_at=str(a.get("created_at") or ""),
        pushed_at=str(a.get("updated_at") or ""),
    )


def crawl_workflowhub(mode: str) -> list[dict[str, Any]]:
    index = http_get_json("https://workflowhub.eu/workflows.json", timeout=90)
    ids = sorted((int(e["id"]) for e in (index.get("data") or []) if str(e.get("id", "")).isdigit()), reverse=True)
    if mode == "weekly":
        ids = ids[:120]
    if not ids:
        return []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(ids))) as pool:
        return [rec for rec in pool.map(_fetch_workflowhub_detail, ids) if rec is not None]


# ---------------------------------------------------------------------------
# 7. Research Software Directory (NL eScience) + Helmholtz RSD — biology subset
# ---------------------------------------------------------------------------

def _crawl_one_rsd(base: str, label: str) -> list[dict[str, Any]]:
    sw = http_get_json(f"{base}/api/v1/software?select=id,slug,brand_name,short_statement,get_started_url&is_published=eq.true&limit=5000")
    try:
        repos = http_get_json(f"{base}/api/v1/repository_url?select=software,url&limit=10000")
    except Exception:
        repos = []
    try:
        kws = http_get_json(f"{base}/api/v1/keyword_for_software?select=software,keyword(value)&limit=50000")
    except Exception:
        kws = []
    repo_by_sw = {r.get("software"): r.get("url") for r in repos or []}
    kw_by_sw: dict[str, list[str]] = {}
    for k in kws or []:
        val = ((k.get("keyword") or {}).get("value") or "").strip()
        if val:
            kw_by_sw.setdefault(k.get("software"), []).append(val)
    out = []
    for s in sw or []:
        name = str(s.get("brand_name") or "").strip()
        desc = s.get("short_statement") or ""
        topics = kw_by_sw.get(s.get("id"), [])
        if not name or not is_bio(name, desc, " ".join(topics)):
            continue
        repo = str(repo_by_sw.get(s.get("id")) or "")
        out.append(make_record(
            rec_id=f"{label}:{s.get('slug')}",
            full_name=f"{label}:{name}",
            platform="biotools",
            source="rsd",
            url=f"{base}/software/{s.get('slug')}",
            github_url=extract_github_url(repo, s.get("get_started_url") or ""),
            description=desc,
            topics=topics[:10],
            homepage=s.get("get_started_url") or "",
        ))
    return out


def crawl_rsd(mode: str) -> list[dict[str, Any]]:
    out = []
    for base, label in (("https://research-software-directory.org", "rsd"), ("https://helmholtz.software", "helmholtz")):
        try:
            out.extend(_crawl_one_rsd(base, label))
        except Exception as e:
            print(f"  [rsd] {base} failed: {e}", flush=True)
    return out


# ---------------------------------------------------------------------------
# 8. Zenodo
# ---------------------------------------------------------------------------

ZENODO_QUERIES = [
    "bioinformatics", "genomics pipeline", "RNA-seq", "single-cell", "spatial transcriptomics", "proteomics",
    "metabolomics", "metagenomics", "microbiome", "phylogenetics", "population genetics", "genome assembly",
    "variant calling", "protein structure", "molecular dynamics protein", "cryo-EM", "systems biology",
    "SBML", "synthetic biology", "neuroscience", "neuroimaging", "electrophysiology", "spike sorting",
    "bioimage analysis", "microscopy image analysis", "ecology", "biodiversity", "species distribution model",
    "bioacoustics", "epidemiology model", "immunoinformatics", "cancer genomics", "GWAS", "Snakemake workflow",
    "Nextflow pipeline", "Galaxy workflow",
]


def crawl_zenodo(mode: str) -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    # Anonymous Zenodo requests are capped at 25 records/page (100 with ZENODO_TOKEN)
    token = os.environ.get("ZENODO_TOKEN", "").strip()
    size = 100 if token else 25
    pages = 1 if mode == "weekly" else (4 if token else 10)
    auth = {"Authorization": f"Bearer {token}"} if token else None
    for q in ZENODO_QUERIES:
        for page in range(1, pages + 1):
            url = (
                "https://zenodo.org/api/records?q=" + urllib.parse.quote(q)
                + f"&type=software&size={size}&page={page}&sort=mostviewed"
            )
            try:
                d = http_get_json(url, min_interval=1.1, headers=auth)
            except Exception:
                break
            hits = (d.get("hits") or {}).get("hits") or []
            for h in hits:
                md = h.get("metadata") or {}
                concept = str(h.get("conceptrecid") or h.get("id"))
                if concept in out:
                    continue
                title = clean_html(md.get("title"), 120)
                desc = clean_html(md.get("description"), 420)
                if not title or not is_bio(title, desc, " ".join(md.get("keywords") or [])):
                    continue
                related = [ri.get("identifier") for ri in (md.get("related_identifiers") or []) if isinstance(ri, dict)]
                stats = h.get("stats") or {}
                lic = md.get("license")
                concept_doi = h.get("conceptdoi") or ""
                out[concept] = make_record(
                    rec_id=f"zenodo:{concept}",
                    full_name=f"zenodo:{title}",
                    platform="zenodo",
                    source="zenodo",
                    url=f"https://doi.org/{concept_doi}" if concept_doi else str((h.get("links") or {}).get("self_html") or ""),
                    github_url=_safe_gh(related, md.get("description") or ""),
                    description=desc,
                    downloads=int(stats.get("unique_downloads") or stats.get("downloads") or 0),
                    license_str=(lic.get("id") if isinstance(lic, dict) else str(lic or "")),
                    topics=list(md.get("keywords") or [])[:10],
                    release_tag=str(md.get("version") or ""),
                    created_at=str(md.get("publication_date") or h.get("created") or ""),
                    pushed_at=str(h.get("modified") or ""),
                )
            if len(hits) < size:
                break
    return list(out.values())


# ---------------------------------------------------------------------------
# 9. Hugging Face Hub
# ---------------------------------------------------------------------------

HF_QUERIES = [
    "protein", "esm", "dna", "genomic", "genome", "rna", "single-cell", "scgpt", "geneformer", "biology",
    "biomedical", "pubmed", "bioinformatics", "histopathology", "pathology", "microscopy", "cell segmentation",
    "brain", "eeg", "species", "bird", "bioacoustic", "plant", "antibody", "peptide", "enzyme", "nucleotide",
    "virus", "medical image", "clinical",
]
HF_TAG_HINTS = re.compile(
    r"protein|\besm|\bdna\b|genom|\brna\b|single[-_ ]?cell|scgpt|geneformer|\bbio|pubmed|patholog|microscop|"
    r"cell[-_ ]?seg|\bbrain|\beeg\b|species|bird|bioacoust|plant|antibod|peptide|enzyme|nucleotide|virus|"
    r"medical|clinical|radiolog|biomed|chemprot|ncbi|uniprot|alphafold|dnabert|nucleotide[-_]transformer",
    re.I,
)
HF_NOISE_RE = re.compile(
    r"(?:^|/)(?:mradermacher|bartowski|thebloke|quantfactory|lmstudio-community|unsloth|"
    r"open-llm-leaderboard|tensorblock|featherless-ai-quants|rich-?ai)/|-gguf\b|-awq\b|-gptq\b|-exl2\b|-mlx\b",
    re.I,
)


def crawl_huggingface(mode: str) -> list[dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for kind, base in (("model", "https://huggingface.co/api/models"), ("dataset", "https://huggingface.co/api/datasets")):
        for q in HF_QUERIES:
            url = f"{base}?search={urllib.parse.quote(q)}&limit=100&sort=downloads&direction=-1&full=true"
            try:
                items = http_get_json(url, min_interval=0.5)
            except Exception:
                continue
            for it in items or []:
                rid = str(it.get("id") or it.get("modelId") or "")
                key = f"hf:{kind}:{rid.lower()}"
                if not rid or key in out:
                    continue
                downloads = int(it.get("downloads") or 0)
                likes = int(it.get("likes") or 0)
                if downloads < 50 and likes < 3:
                    continue  # personal scratch uploads
                tags = [t for t in (it.get("tags") or []) if isinstance(t, str) and ":" not in t]
                card = it.get("cardData") or {}
                if not (HF_TAG_HINTS.search(rid) or HF_TAG_HINTS.search(" ".join(tags))):
                    continue
                if GENERIC_TRAP_RE.search(rid + " " + " ".join(tags)):
                    continue
                # Quantized re-uploads and leaderboard dumps of general chat LLMs are not biology tools
                if HF_NOISE_RE.search(rid) or {"gguf", "conversational", "text-generation-inference"} & set(tags):
                    continue
                pipeline = it.get("pipeline_tag") or ""
                desc = str(card.get("pretty_name") or "")
                desc = (desc + " — " if desc else "") + f"Hugging Face {kind}" + (f" for {pipeline}" if pipeline else "") + (
                    " (tags: " + ", ".join(tags[:6]) + ")" if tags else ""
                )
                lic = card.get("license")
                out[key] = make_record(
                    rec_id=key,
                    full_name=f"hf:{rid}",
                    platform="huggingface",
                    source="huggingface",
                    url=f"https://huggingface.co/{'datasets/' if kind == 'dataset' else ''}{rid}",
                    description=desc,
                    stars=likes,
                    downloads=downloads,
                    language="Python",
                    license_str=str(lic[0] if isinstance(lic, list) and lic else (lic or "")),
                    topics=tags[:10],
                    created_at=str(it.get("createdAt") or ""),
                    pushed_at=str(it.get("lastModified") or ""),
                    install_cmd=f"hf download {rid}" + (" --repo-type dataset" if kind == "dataset" else ""),
                )
    return list(out.values())


# ---------------------------------------------------------------------------
# 10. Europe PMC — software papers in bioinformatics journals
# ---------------------------------------------------------------------------

# (journal, ISSNs, require a code-repository link in the abstract)
EPMC_JOURNALS = [
    ("Bioinformatics", ["1367-4803", "1367-4811"], False),
    ("BMC Bioinformatics", ["1471-2105"], False),
    ("Nucleic Acids Research", ["0305-1048", "1362-4962"], True),
    ("Genome Biology", ["1474-760X", "1465-6906"], True),
    ("PLOS Computational Biology", ["1553-734X", "1553-7358"], True),
    ("GigaScience", ["2047-217X"], True),
    ("NAR Genomics and Bioinformatics", ["2631-9268"], False),
    ("Bioinformatics Advances", ["2635-0041"], False),
    ("Methods in Ecology and Evolution", ["2041-210X"], True),
    ("Molecular Ecology Resources", ["1755-098X", "1755-0998"], True),
]
_REPO_LINK_RE = re.compile(
    r"(github\.com|gitlab\.|bitbucket\.org|sourceforge\.net|bioconductor\.org|cran\.r-project\.org|pypi\.org|codeberg\.org)",
    re.I,
)
_SOFTWARE_WORD_RE = re.compile(
    r"\b(software|package|tool|toolkit|pipeline|program|library|web ?server|implementation|framework|"
    r"plugin|plug-in|workflow|application|R package|python)\b",
    re.I,
)
_AVAIL_RE = re.compile(r"availability(?: and implementation)?\s*[:.]?\s*(.{20,300}?)(?:(?<=[.!?])\s|$)", re.I)


EPMC_RETRY_ROUNDS = 3
EPMC_RETRY_WAIT_S = 240.0


def crawl_europepmc(mode: str) -> list[dict[str, Any]]:
    """Mine software papers journal by journal. Europe PMC answers 503 during short outages, so journals
    that fail are retried in later rounds. If every journal still fails, raise so the run keeps the
    previous snapshot rather than publishing an empty journals platform."""
    out: dict[str, dict[str, Any]] = {}
    pending = list(EPMC_JOURNALS)
    for round_no in range(EPMC_RETRY_ROUNDS + 1):
        if round_no:
            print(f"  [europepmc] retry round {round_no}: {len(pending)} journal(s) after {EPMC_RETRY_WAIT_S:.0f}s", flush=True)
            time.sleep(EPMC_RETRY_WAIT_S)
        pending = [j for j in pending if not _epmc_journal(mode, j, out)]
        if not pending:
            break
    if pending and len(pending) == len(EPMC_JOURNALS):
        raise RuntimeError(f"Europe PMC unavailable for all {len(EPMC_JOURNALS)} journals")
    if pending:
        print(f"  [europepmc] gave up on: {', '.join(j[0] for j in pending)}", flush=True)
    return list(out.values())


def _epmc_journal(mode: str, journal: tuple[Any, ...], out: dict[str, dict[str, Any]]) -> bool:
    """Fetch one journal's software papers into `out`. Return False if Europe PMC failed before any page."""
    jname, issns, need_repo = journal
    pages = 1 if mode == "weekly" else 4
    sort = "P_PDATE_D desc" if mode == "weekly" else "CITED desc"
    issn_q = " OR ".join(f'ISSN:"{i}"' for i in issns)
    query = f'({issn_q}) AND SRC:MED AND (ABSTRACT:"github" OR ABSTRACT:"available at" OR ABSTRACT:"availability")'
    cursor = "*"
    for page_no in range(pages):
        url = (
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=" + urllib.parse.quote(query)
            + "&format=json&resultType=core&pageSize=500&sort=" + urllib.parse.quote(sort)
            + "&cursorMark=" + urllib.parse.quote(cursor)
        )
        try:
            d = http_get_json(url, timeout=120, min_interval=1.0)
        except Exception as e:
            print(f"  [europepmc] {jname} failed: {e}", flush=True)
            if page_no == 0:
                return False
            break
        results = (d.get("resultList") or {}).get("result") or []
        for r in results:
            title = clean_html(r.get("title"), 200).rstrip(".")
            abstract = clean_html(r.get("abstractText"), 4000)
            if not title or not abstract:
                continue
            has_repo = bool(_REPO_LINK_RE.search(abstract))
            if need_repo and not has_repo:
                continue
            if not has_repo and not _SOFTWARE_WORD_RE.search(title + " " + abstract[:800]):
                continue
            pmid = str(r.get("pmid") or r.get("id") or "")
            doi = str(r.get("doi") or "")
            key = doi.lower() or pmid
            if not key or key in out:
                continue
            sentences = re.split(r"(?<=[.!?])\s+", abstract)
            desc = " ".join(s for s in sentences[:3] if not s.lower().startswith("supplementary"))
            avail = _AVAIL_RE.search(abstract)
            if avail and avail.group(1) not in desc:
                desc = f"{desc} Availability: {avail.group(1)}"
            kws = [str(k) for k in ((r.get("keywordList") or {}).get("keyword") or [])][:6]
            mesh = [
                str(m.get("descriptorName"))
                for m in ((r.get("meshHeadingList") or {}).get("meshHeading") or [])
                if isinstance(m, dict) and m.get("descriptorName")
            ][:4]
            out[key] = make_record(
                rec_id=f"europepmc:{pmid or doi}",
                full_name=f"journal:{title}",
                platform="journals",
                source="europepmc",
                url=f"https://doi.org/{doi}" if doi else f"https://europepmc.org/article/MED/{pmid}",
                github_url=_safe_gh(abstract),
                description=f"{jname}: {desc}",
                stars=int(r.get("citedByCount") or 0),
                topics=kws + mesh + ["bioinformatics"],
                created_at=str(r.get("firstPublicationDate") or r.get("pubYear") or ""),
                is_peer_reviewed=True,
            )
        nxt = d.get("nextCursorMark")
        if not nxt or nxt == cursor or len(results) < 500:
            break
        cursor = nxt
    print(f"  [europepmc] after {jname}: {len(out)} papers", flush=True)
    return True


CONNECTORS = [
    ("biotools", crawl_biotools),
    ("bioconductor", crawl_bioconductor),
    ("cran", crawl_cran),
    ("galaxy", crawl_galaxy),
    ("nfcore", crawl_nfcore),
    ("workflowhub", crawl_workflowhub),
    ("rsd", crawl_rsd),
    ("zenodo", crawl_zenodo),
    ("huggingface", crawl_huggingface),
    ("europepmc", crawl_europepmc),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Crawl life-science registries, workflow hubs, archives, AI hubs and journals for OpenBioIndex.")
    parser.add_argument("--mode", choices=["full", "weekly"], default="full")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--sources", type=str, default="", help="Optional comma-separated subset of sources.")
    args = parser.parse_args()
    selected = {s.strip().lower() for s in args.sources.split(",") if s.strip()} or None
    return run_connectors("crawl_science_ai.py", CONNECTORS, args.mode, args.out, selected)


if __name__ == "__main__":
    sys.exit(main())
