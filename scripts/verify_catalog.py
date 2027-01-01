"""
Verification gate for the OpenBioIndex multi-platform catalog.

Ensures:
  - Scale >= MIN_TOTAL verified entries & repos.json < 32 MB raw and < 12 MB gzip
   - Valid v2 schema (21 fields, 12 platforms with >= 10 populated, 29 sources, 15 domains / 81 subfields)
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
from normalizers import normalize_homepage, sanitize_install_cmd  # noqa: E402
from taxonomy import DOMAINS, PLATFORMS, PLATFORM_INDEX, SOURCES, SUBCATEGORY_LIST  # noqa: E402

MIN_TOTAL = 15000
MAX_RAW_MB = 32.0
MAX_GZIP_MB = 12.0
TOP_SHARD_ROWS = 200
MAX_TOP_RAW_KB = 150.0
MAX_TOP_GZIP_KB = 50.0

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
    "rachis-org/rachis",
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

# Minimum records per non-GitHub platform once the external crawlers have run. These catch a connector
# that collapsed; they sit at roughly 60-70% of the first full crawl (Dec 2026). Packages that also live on
# GitHub are folded into their GitHub row, so registry platforms count only GitHub-less entries.
PLATFORM_FLOORS = {
    "gitlab": 150,
    "bioconductor": 900,
    "conda-pypi": 800,
    "biotools": 1500,
    "workflows": 200,
    "julia-matlab": 3,
    "zenodo": 100,
    "huggingface": 100,
    "journals": 60,
    "sourceforge": 20,
    "academic-web": 20,
}


def _has(rows: list[list], platform: str, needle: str, source: str | None = None) -> bool:
    """True when a row on `platform` matches `needle`, or, given `source`, a GitHub row that the
    `source` channel also lists (a registry package folded into its GitHub repository)."""
    pidx = PLATFORM_INDEX[platform]
    n = needle.lower()
    bit = (1 << SOURCES.index(source)) if source else 0
    return any(
        (r[18] == pidx or (bit and r[18] == 0 and int(r[12]) & bit))
        and (n in r[0].lower() or n in str(r[19]).lower())
        for r in rows
    )


def main() -> int:
    meta_path = PUBLIC_DATA / "meta.json"
    repos_path = PUBLIC_DATA / "repos.json"
    repos_top_path = PUBLIC_DATA / "repos_top.json"
    changelog_path = PUBLIC_DATA / "weekly_changelog.json"

    for p in (meta_path, repos_path, repos_top_path, changelog_path):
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

    failures: list[str] = []

    def fail(msg: str) -> None:
        print(f"FAIL: {msg}")
        failures.append(msg)

    # 2. Scale & file size
    total = len(rows)
    print(f"Total verified entries: {total}")
    if total < MIN_TOTAL:
        fail(f"Expected >= {MIN_TOTAL:,} verified entries, got {total}")
    if meta.get("total_repos") != total:
        fail(f"meta.total_repos ({meta.get('total_repos')}) != len(rows) ({total})")
    # The browser downloads repos.json gzip-compressed (GitHub Pages), so the wire size is the binding limit
    raw_bytes = repos_path.read_bytes()
    size_mb = len(raw_bytes) / (1024 * 1024)
    gz_mb = len(gzip.compress(raw_bytes, compresslevel=6, mtime=0)) / (1024 * 1024)
    print(f"repos.json size: {size_mb:.2f} MB raw, {gz_mb:.2f} MB gzip")
    if size_mb > MAX_RAW_MB or gz_mb > MAX_GZIP_MB:
        fail(f"repos.json too large ({size_mb:.2f} MB raw / {gz_mb:.2f} MB gzip; limits {MAX_RAW_MB} / {MAX_GZIP_MB} MB)")

    # 2a. Validate frequency-sorted topicsVocab dictionary & column 13 index bounds
    topics_vocab = repos_data.get("topicsVocab")
    vocab_ok = isinstance(topics_vocab, list) and len(topics_vocab) > 0 and all(isinstance(t, str) for t in topics_vocab)
    if not vocab_ok:
        fail("repos.json must include a non-empty string list topicsVocab")
        topics_vocab = []
    elif len(set(topics_vocab)) != len(topics_vocab):
        fail("repos.json topicsVocab contains duplicate entries")
    vocab_len = len(topics_vocab)
    if vocab_len > 0:
        bad_topic_err = None
        for idx, r in enumerate(rows):
            row_topics = r[13] if len(r) > 13 else None
            if not isinstance(row_topics, list):
                bad_topic_err = f"Row {idx} ({r[0]}) column 13 topics is not a list"
                break
            for ti in row_topics:
                if not isinstance(ti, int) or isinstance(ti, bool) or ti < 0 or ti >= vocab_len:
                    bad_topic_err = f"Row {idx} ({r[0]}) has invalid topicsVocab index: {ti!r} (vocab len={vocab_len})"
                    break
            if bad_topic_err:
                break
        if bad_topic_err:
            fail(bad_topic_err)
        else:
            print(f"topicsVocab terms: {vocab_len:,} (all column 13 indices validated)")

    # 2b. Progressive Stage 1 shard (repos_top.json)
    top_raw_bytes = repos_top_path.read_bytes()
    top_raw_kb = len(top_raw_bytes) / 1024
    top_gz_kb = len(gzip.compress(top_raw_bytes, compresslevel=6, mtime=0)) / 1024
    print(f"repos_top.json size: {top_raw_kb:.2f} KiB raw, {top_gz_kb:.2f} KiB gzip")
    if top_raw_kb > MAX_TOP_RAW_KB or top_gz_kb > MAX_TOP_GZIP_KB:
        fail(
            f"repos_top.json too large ({top_raw_kb:.2f} KiB raw / {top_gz_kb:.2f} KiB gzip; "
            f"limits {MAX_TOP_RAW_KB:.0f} / {MAX_TOP_GZIP_KB:.0f} KiB)"
        )
    top_data = json.loads(top_raw_bytes.decode("utf-8"))
    if "topicsVocab" in top_data:
        fail("repos_top.json must stay self-contained without topicsVocab")
    top_rows = top_data.get("rows") or []
    top_fields = top_data.get("fields") or []
    desc_path = PUBLIC_DATA / "desc_zh.json"
    translations = json.loads(desc_path.read_text(encoding="utf-8")) if desc_path.exists() else {}
    names = [str(row[0]).lower() for row in top_rows]
    expected_zh = {key: translations[key] for key in names if key in translations}
    if top_data.get("generated_at") != meta.get("generated_at") or top_data.get("descZhMap") != expected_zh:
        fail("repos_top.json contains outdated metadata or translations")
    if top_data.get("v") != 2 or top_fields != fields:
        fail(f"repos_top.json schema mismatch (v={top_data.get('v')}, fields={len(top_fields)})")
    expected_top_rows = []
    for r in rows:
        if (int(r[8]) & 1) == 0:
            decoded_row = list(r)
            if vocab_len > 0:
                decoded_row[13] = [
                    topics_vocab[ti]
                    for ti in r[13]
                    if isinstance(ti, int) and not isinstance(ti, bool) and 0 <= ti < vocab_len
                ]
            expected_top_rows.append(decoded_row)
            if len(expected_top_rows) >= TOP_SHARD_ROWS:
                break
    if len(top_rows) != TOP_SHARD_ROWS:
        fail(f"Expected {TOP_SHARD_ROWS} non-archived rows in repos_top.json, got {len(top_rows)}")
    if any((int(r[8]) & 1) != 0 for r in top_rows):
        fail("repos_top.json contains archived rows")
    if top_rows != expected_top_rows:
        fail("repos_top.json rows do not match the top non-archived prefix of repos.json")

    # 3. Platform coverage & floors
    plat_counts = {p["id"]: int(p.get("count") or 0) for p in platforms_meta}
    populated = [k for k, v in plat_counts.items() if v > 0]
    print(f"Populated platforms: {len(populated)}/{len(PLATFORMS)}")
    for p in platforms_meta:
        print(f"  Platform {p['id']:<14} -> {p['count']:>6}")
    if len(populated) < 10:
        fail(f"Expected >= 10 populated platforms, got {len(populated)}")
    low = {k: (plat_counts.get(k, 0), v) for k, v in PLATFORM_FLOORS.items() if plat_counts.get(k, 0) < v}
    if low:
        fail(f"Platforms below floor (count, floor): {low}")

    # 4. 15 domains / 81 subfields coverage
    domains = meta.get("domains") or []
    if len(domains) != len(DOMAINS) or len(DOMAINS) != 15:
        fail(f"Expected 15 domains, got {len(domains)}")
    n_subs = sum(len(d.get("subcategories") or []) for d in domains)
    if n_subs != len(SUBCATEGORY_LIST):
        fail(f"Expected {len(SUBCATEGORY_LIST)} subfields in meta, got {n_subs}")
    for d in domains:
        print(f"  Domain {d['id']:<24} -> {d['count']:>6}")
        if d["count"] < 100:
            fail(f"Domain {d['id']} has too few entries ({d['count']})")
        empty = [s["id"] for s in d.get("subcategories") or [] if int(s.get("count") or 0) < 5]
        if empty:
            fail(f"Subfields with < 5 entries in {d['id']}: {empty}")

    # 5. Row integrity
    expected_len = len(fields)
    for i, r in enumerate(rows):
        if len(r) != expected_len:
            fail(f"Row width mismatch at index {i} ({r[0]}): {len(r)} != {expected_len}")
            break
        pidx = r[18]
        if not isinstance(pidx, int) or pidx < 0 or pidx >= len(PLATFORMS):
            fail(f"Invalid platformIdx {pidx} on {r[0]}")
            break
        if (pidx != 0) != bool(int(r[8]) & 32):
            fail(f"isNonGithub flag mismatch on {r[0]} (platformIdx={pidx}, flags={r[8]})")
            break
        if pidx != 0 and not str(r[19] or "").startswith("http"):
            fail(f"Missing canonical URL for non-GitHub row {r[0]} (url={r[19]!r})")
            break

    # 6. GitHub benchmarks
    indexed = {r[0].lower() for r in rows}
    # A benchmark repo that was renamed or transferred is indexed under its new slug
    aliases_path = ROOT_DIR / ".cache" / "gh_aliases.json"
    aliases = json.loads(aliases_path.read_text(encoding="utf-8")) if aliases_path.exists() else {}
    missing = [b for b in REQUIRED_BENCHMARKS if b.lower() not in indexed and aliases.get(b.lower()) not in indexed]
    if missing:
        fail(f"Missing GitHub benchmark repos: {missing}")

    # 7. Non-GitHub benchmarks
    checks = [
        ("BLAST+ (academic)", _has(rows, "academic-web", "blast")),
        ("DESeq2 on Bioconductor", _has(rows, "bioconductor", "deseq2", "bioconductor")),
        ("limma on Bioconductor", _has(rows, "bioconductor", "limma", "bioconductor")),
        ("BUSCO on GitLab", _has(rows, "gitlab", "ezlab/busco", "gitlab")),
        ("Bowtie on SourceForge", _has(rows, "sourceforge", "bowtie", "sourceforge")),
    ]
    failed = [label for label, ok in checks if not ok]
    if failed:
        fail(f"Missing non-GitHub benchmarks: {failed}")
    else:
        print("Non-GitHub benchmarks: " + ", ".join(label for label, _ in checks) + " = OK")

    # 8. Zero forbidden traps (exact or platform-prefixed)
    trap_set = {t.lower() for t in FORBIDDEN_TRAPS}
    leaked = [r[0] for r in rows if r[0].lower() in trap_set or r[0].lower().split(":", 1)[-1] in trap_set]
    if leaked:
        fail(f"Trap repos leaked into catalog: {leaked}")

    # 9. Metadata hygiene
    bad_homepages = [r[0] for r in rows if r[14] and not normalize_homepage(r[14])]
    if bad_homepages:
        fail(f"Found {len(bad_homepages)} malformed homepages: {bad_homepages[:10]}")
    bad_install_cmds = [
        (r[0], r[20])
        for r in rows
        if len(r) > 20 and r[20] and sanitize_install_cmd(str(r[20])) != str(r[20])
    ]
    if bad_install_cmds:
        fail(f"Found {len(bad_install_cmds)} unsafe installCmd value(s): {bad_install_cmds[:10]}")
    lic_names = [str(x.get("name") or "") for x in (meta.get("licenses") or []) if x.get("name")]
    lic_seen: dict[str, str] = {}
    lic_dupes = []
    for n in lic_names:
        if n.lower() in lic_seen:
            lic_dupes.append((lic_seen[n.lower()], n))
        else:
            lic_seen[n.lower()] = n
    if lic_dupes:
        fail(f"Case-duplicate licenses in meta.json: {lic_dupes[:20]}")
    lang_names = [str(x.get("name") or "") for x in (meta.get("languages") or []) if x.get("name")]
    if len(lang_names) != len({n.lower() for n in lang_names}) or "FORTRAN" in lang_names:
        fail(f"Case-duplicate or non-canonical language names: {lang_names[:20]}")

    if desc_path.exists() and len(translations) < 300:
        fail(f"Expected curated desc_zh >= 300, got {len(translations)}")

    if failures:
        print(f"\nSUMMARY: {len(failures)} check(s) failed:")
        for f_msg in failures:
            print(f"  - {f_msg}")
        return 1
    print("PASS: OpenBioIndex multi-platform catalog verified successfully!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
