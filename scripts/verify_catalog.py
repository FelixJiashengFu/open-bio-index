"""
Verification gate for the OpenBioIndex multi-platform catalog.

Ensures:
  - Scale >= MIN_TOTAL verified entries & repos.json < 32 MB raw and < 12 MB gzip
  - Valid v2 schema (21 fields, 12 platforms with >= 10 populated, 29 sources, 14 domains / 74 subfields)
  - All GitHub benchmark repos across every biology domain
  - Non-GitHub benchmarks (DESeq2 and limma on Bioconductor, BLAST+ academic, BUSCO on GitLab,
    Bowtie on SourceForge) plus per-platform volume floors
  - Zero forbidden homonym traps (Biome, GitLens, Evolution API, Pathway, YARA, Electron, ...)
  - Consistent v2 flags/URLs and clean license/language/homepage metadata
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
PUBLIC_DATA = ROOT_DIR / "public" / "data"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from normalizers import normalize_homepage  # noqa: E402
from taxonomy import DOMAINS, PLATFORMS, PLATFORM_INDEX, SOURCES, SUBCATEGORY_LIST  # noqa: E402

MIN_TOTAL = 15000
MAX_RAW_MB = 32.0
MAX_GZIP_MB = 12.0

REQUIRED_BENCHMARKS = [
    "lh3/minimap2",
    "samtools/samtools",
    "broadinstitute/gatk",
    "COMBINE-lab/salmon",
    "alexdobin/STAR",
    "scverse/scanpy",
    "satijalab/seurat",
    "scverse/scvi-tools",
    "google-deepmind/alphafold",
    "sokrypton/ColabFold",
    "RosettaCommons/RFdiffusion",
    "biopython/biopython",
    "nextflow-io/nextflow",
    "snakemake/snakemake",
    "galaxyproject/galaxy",
    "iqtree/iqtree2",
    "qiime2/qiime2",
    "mne-tools/mne-python",
    "MouseLand/cellpose",
    "DeepLabCut/DeepLabCut",
    "napari/napari",
    "openmm/openmm",
    "deeptools/deepTools",
    "ablab/spades",
]

FORBIDDEN_TRAPS = [
    "biomejs/biome",
    "gitkraken/vscode-gitlens",
    "EvolutionAPI/evolution-api",
    "pathwaycom/pathway",
    "VirusTotal/yara",
    "electron/electron",
    "spf13/cobra",
    "home-assistant/frontend",
    "sindresorhus/awesome",
    "vinta/awesome-python",
    "ollama/ollama",
    "langchain-ai/langchain",
    "Unity-Technologies/ml-agents",
    "nvim-telescope/telescope.nvim",
]

# Minimum records per non-GitHub platform once the external crawlers have run
PLATFORM_FLOORS = {
    "gitlab": 150,
    "bioconductor": 1500,
    "conda-pypi": 800,
    "biotools": 1500,
    "workflows": 200,
    "julia-matlab": 30,
    "zenodo": 100,
    "huggingface": 100,
    "journals": 300,
    "sourceforge": 20,
    "academic-web": 20,
}


def _has(rows: list[list], platform: str, needle: str) -> bool:
    pidx = PLATFORM_INDEX[platform]
    n = needle.lower()
    return any(r[18] == pidx and (n in r[0].lower() or n in str(r[19]).lower()) for r in rows)


def main() -> int:
    meta_path = PUBLIC_DATA / "meta.json"
    repos_path = PUBLIC_DATA / "repos.json"
    changelog_path = PUBLIC_DATA / "weekly_changelog.json"

    for p in (meta_path, repos_path, changelog_path):
        if not p.exists():
            print(f"FAIL: Missing required output file {p}")
            return 1

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    repos_data = json.loads(repos_path.read_text(encoding="utf-8"))
    rows = repos_data.get("rows") or []
    fields = repos_data.get("fields") or []

    # 1. Schema version & tuple width
    if meta.get("v") != 2 or repos_data.get("v") != 2:
        print(f"FAIL: Expected v2 schema, got meta.v={meta.get('v')}, repos.v={repos_data.get('v')}")
        return 1
    if len(fields) != 21:
        print(f"FAIL: Expected 21 fields in v2 repos.json, got {len(fields)}")
        return 1
    if meta.get("sources") != SOURCES:
        print(f"FAIL: meta.sources mismatch (expected {len(SOURCES)} canonical sources)")
        return 1
    platforms_meta = meta.get("platforms") or []
    if [p.get("id") for p in platforms_meta] != [p["id"] for p in PLATFORMS]:
        print("FAIL: meta.platforms does not match the canonical 12-platform contract")
        return 1

    # 2. Scale & file size
    total = len(rows)
    print(f"Total verified entries: {total}")
    if total < MIN_TOTAL:
        print(f"FAIL: Expected >= {MIN_TOTAL:,} verified entries, got {total}")
        return 1
    if meta.get("total_repos") != total:
        print(f"FAIL: meta.total_repos ({meta.get('total_repos')}) != len(rows) ({total})")
        return 1
    # The browser downloads repos.json gzip-compressed (GitHub Pages), so the wire size is the binding limit
    raw_bytes = repos_path.read_bytes()
    size_mb = len(raw_bytes) / (1024 * 1024)
    gz_mb = len(gzip.compress(raw_bytes, compresslevel=6, mtime=0)) / (1024 * 1024)
    print(f"repos.json size: {size_mb:.2f} MB raw, {gz_mb:.2f} MB gzip")
    if size_mb > MAX_RAW_MB or gz_mb > MAX_GZIP_MB:
        print(f"FAIL: repos.json too large ({size_mb:.2f} MB raw / {gz_mb:.2f} MB gzip; limits {MAX_RAW_MB} / {MAX_GZIP_MB} MB)")
        return 1

    # 3. Platform coverage & floors
    plat_counts = {p["id"]: int(p.get("count") or 0) for p in platforms_meta}
    populated = [k for k, v in plat_counts.items() if v > 0]
    print(f"Populated platforms: {len(populated)}/{len(PLATFORMS)}")
    for p in platforms_meta:
        print(f"  Platform {p['id']:<14} -> {p['count']:>6}")
    if len(populated) < 10:
        print(f"FAIL: Expected >= 10 populated platforms, got {len(populated)}")
        return 1
    low = {k: (plat_counts.get(k, 0), v) for k, v in PLATFORM_FLOORS.items() if plat_counts.get(k, 0) < v}
    if low:
        print(f"FAIL: Platforms below floor (count, floor): {low}")
        return 1

    # 4. 14 domains / 74 subfields coverage
    domains = meta.get("domains") or []
    if len(domains) != len(DOMAINS) or len(DOMAINS) != 14:
        print(f"FAIL: Expected 14 domains, got {len(domains)}")
        return 1
    n_subs = sum(len(d.get("subcategories") or []) for d in domains)
    if n_subs != len(SUBCATEGORY_LIST):
        print(f"FAIL: Expected {len(SUBCATEGORY_LIST)} subfields in meta, got {n_subs}")
        return 1
    for d in domains:
        print(f"  Domain {d['id']:<24} -> {d['count']:>6}")
        if d["count"] < 100:
            print(f"FAIL: Domain {d['id']} has too few entries ({d['count']})")
            return 1
        empty = [s["id"] for s in d.get("subcategories") or [] if int(s.get("count") or 0) < 5]
        if empty:
            print(f"FAIL: Subfields with < 5 entries in {d['id']}: {empty}")
            return 1

    # 5. Row integrity
    expected_len = len(fields)
    for i, r in enumerate(rows):
        if len(r) != expected_len:
            print(f"FAIL: Row width mismatch at index {i} ({r[0]}): {len(r)} != {expected_len}")
            return 1
        pidx = r[18]
        if not isinstance(pidx, int) or pidx < 0 or pidx >= len(PLATFORMS):
            print(f"FAIL: Invalid platformIdx {pidx} on {r[0]}")
            return 1
        if (pidx != 0) != bool(int(r[8]) & 32):
            print(f"FAIL: isNonGithub flag mismatch on {r[0]} (platformIdx={pidx}, flags={r[8]})")
            return 1
        if pidx != 0 and not str(r[19] or "").startswith("http"):
            print(f"FAIL: Missing canonical URL for non-GitHub row {r[0]} (url={r[19]!r})")
            return 1

    # 6. GitHub benchmarks
    indexed = {r[0].lower() for r in rows}
    missing = [b for b in REQUIRED_BENCHMARKS if b.lower() not in indexed]
    if missing:
        print(f"FAIL: Missing GitHub benchmark repos: {missing}")
        return 1

    # 7. Non-GitHub benchmarks
    checks = [
        ("BLAST+ (academic)", _has(rows, "academic-web", "blast")),
        ("DESeq2 on Bioconductor", _has(rows, "bioconductor", "deseq2")),
        ("limma on Bioconductor", _has(rows, "bioconductor", "limma")),
        ("BUSCO on GitLab", _has(rows, "gitlab", "ezlab/busco")),
        ("Bowtie on SourceForge", _has(rows, "sourceforge", "bowtie")),
    ]
    failed = [label for label, ok in checks if not ok]
    if failed:
        print(f"FAIL: Missing non-GitHub benchmarks: {failed}")
        return 1
    print("Non-GitHub benchmarks: " + ", ".join(label for label, _ in checks) + " = OK")

    # 8. Zero forbidden traps (exact or platform-prefixed)
    trap_set = {t.lower() for t in FORBIDDEN_TRAPS}
    leaked = [r[0] for r in rows if r[0].lower() in trap_set or r[0].lower().split(":", 1)[-1] in trap_set]
    if leaked:
        print(f"FAIL: Trap repos leaked into catalog: {leaked}")
        return 1

    # 9. Metadata hygiene
    bad_homepages = [r[0] for r in rows if r[14] and not normalize_homepage(r[14])]
    if bad_homepages:
        print(f"FAIL: Found {len(bad_homepages)} malformed homepages: {bad_homepages[:10]}")
        return 1
    lic_names = [str(x.get("name") or "") for x in (meta.get("licenses") or []) if x.get("name")]
    if len(lic_names) != len({n.lower() for n in lic_names}):
        print(f"FAIL: Case-duplicate licenses in meta.json: {lic_names}")
        return 1
    lang_names = [str(x.get("name") or "") for x in (meta.get("languages") or []) if x.get("name")]
    if len(lang_names) != len({n.lower() for n in lang_names}) or "FORTRAN" in lang_names:
        print(f"FAIL: Case-duplicate or non-canonical language names: {lang_names[:20]}")
        return 1

    desc_zh_path = PUBLIC_DATA / "desc_zh.json"
    if desc_zh_path.exists():
        desc_zh = json.loads(desc_zh_path.read_text(encoding="utf-8"))
        if len(desc_zh) < 300:
            print(f"FAIL: Expected curated desc_zh >= 300, got {len(desc_zh)}")
            return 1

    print("PASS: OpenBioIndex multi-platform catalog verified successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
