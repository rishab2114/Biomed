import unittest

from biomed.traversal import BEAM_WIDTH, BRANCH_LIMIT, MAX_HOPS, explore_paths


class Graph:
    def __init__(self, edges):
        self.adj = {}
        for a, b in edges:
            self.adj.setdefault(a, {})[b] = 0.75
            self.adj.setdefault(b, {})[a] = 0.75

    def edge_weight(self, a, b):
        return self.adj[a][b]


class TraversalTests(unittest.TestCase):
    def test_optional_depth_reaches_thirtieth_hop_without_cycles(self):
        terms = [str(i) for i in range(32)]
        graph = Graph(zip(terms, terms[1:]))
        short = explore_paths(graph, "0", 3)
        long = explore_paths(graph, "0", 30)
        self.assertNotIn("4", short.best_by_target)
        self.assertEqual(long.best_by_target["30"][1], tuple(terms[:31]))
        self.assertNotIn("31", long.best_by_target)
        self.assertNotIn("0", long.best_by_target)

    def test_extended_limit_is_reachable_and_enforced(self):
        terms = [str(i) for i in range(MAX_HOPS + 2)]
        graph = Graph(zip(terms, terms[1:]))
        end = explore_paths(graph, "0", MAX_HOPS)
        self.assertEqual(end.deepest_hop, MAX_HOPS)
        self.assertEqual(end.best_by_target[str(MAX_HOPS)][1], tuple(terms[:MAX_HOPS + 1]))
        self.assertNotIn(str(MAX_HOPS + 1), end.best_by_target)
        with self.assertRaisesRegex(ValueError, "max_hops"):
            explore_paths(graph, "0", MAX_HOPS + 1)

    def test_bound_and_stable_ties(self):
        edges = [("root", f"branch-{i:02}") for i in reversed(range(30))]
        edges.extend([("branch-01", "goal"), ("branch-00", "goal")])
        first = explore_paths(Graph(edges), "root", 30)
        second = explore_paths(Graph(reversed(edges)), "root", 30)
        self.assertEqual(first, second)
        self.assertEqual(first.best_by_target["goal"][1], ("root", "branch-00", "goal"))
        self.assertLessEqual(first.examined_extensions, 30 * BEAM_WIDTH * BRANCH_LIMIT)
