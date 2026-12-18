import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import merge_all_platforms as map_mod  # noqa: E402
from taxonomy import SOURCE_BIT  # noqa: E402


def _rec(name, stars=0, src=("topic",), platform_idx=0, flags=0, quality=20.0, pushed=100):
    mask = 0
    for s in src:
        mask |= SOURCE_BIT[s]
    return {"full_name": name, "stars": stars, "src_mask": mask, "platform_idx": platform_idx,
            "flags": flags, "quality": quality, "pushed_days": pushed}


class LongTailBudgetTests(unittest.TestCase):
    def test_under_budget_keeps_everything(self):
        recs = [_rec(f"a/{i}") for i in range(5)]
        kept, dropped = map_mod.trim_long_tail(recs, budget=10)
        self.assertEqual(dropped, 0)
        self.assertEqual(len(kept), 5)

    def test_trims_weakest_search_only_repos_first(self):
        recs = [
            _rec("seed/tool", stars=0, src=("seed", "topic")),
            _rec("bioc/pkg", stars=0, src=("topic", "bioconductor")),
            _rec("paper/tool", stars=0, src=("readme",), flags=8),
            _rec("cran/x", stars=0, platform_idx=3, flags=32),
            _rec("popular/tool", stars=50, src=("topic",)),
            _rec("org/repo", stars=0, src=("org",)),
            _rec("search/one-star", stars=1, src=("topic",)),
            _rec("search/zero-star", stars=0, src=("readme",)),
        ]
        kept, dropped = map_mod.trim_long_tail(recs, budget=6)
        names = {r["full_name"] for r in kept}
        self.assertEqual(dropped, 2)
        self.assertNotIn("search/zero-star", names)
        self.assertNotIn("search/one-star", names)
        self.assertIn("org/repo", names)

    def test_org_only_repos_go_after_search_only_ones(self):
        recs = [_rec("org/repo", src=("org",)), _rec("search/a", stars=3), _rec("keep/a", stars=100)]
        kept, dropped = map_mod.trim_long_tail(recs, budget=1)
        self.assertEqual(dropped, 2)
        self.assertEqual([r["full_name"] for r in kept], ["keep/a"])


if __name__ == "__main__":
    unittest.main()
