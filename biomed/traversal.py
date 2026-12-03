"""Bounded exploration of paper-backed concept paths."""

from dataclasses import dataclass


MAX_HOPS = 130
BEAM_WIDTH = 32
BRANCH_LIMIT = 16
HOP_DISCOUNT = 0.85


@dataclass
class Traversal:
    best_by_target: dict
    deepest_hop: int = 0
    deepest_path: tuple = ()
    examined_extensions: int = 0


def explore_paths(graph, anchor, max_hops):
    """Keep the strongest simple path per target and cap every depth's frontier."""
    if not 2 <= max_hops <= MAX_HOPS:
        raise ValueError(f"max_hops must be between 2 and {MAX_HOPS}")
    result = Traversal({})
    frontier = [(1.0, (anchor,))]
    links = {}
    for hop in range(1, max_hops + 1):
        extensions = {}
        for score, path in frontier:
            last = path[-1]
            if last not in links:
                links[last] = sorted(
                    ((graph.edge_weight(last, target), target) for target in graph.adj.get(last, {})),
                    key=lambda edge: (-edge[0], edge[1]),
                )[:BRANCH_LIMIT]
            for weight, target in links[last]:
                result.examined_extensions += 1
                if target in path or weight <= 0:
                    continue
                item = (score * weight * HOP_DISCOUNT, (*path, target))
                previous = extensions.get(target)
                if previous is None or (-item[0], item[1]) < (-previous[0], previous[1]):
                    extensions[target] = item
        if not extensions:
            break
        frontier = sorted(extensions.values(), key=lambda item: (-item[0], item[1]))[:BEAM_WIDTH]
        result.deepest_hop = hop
        result.deepest_path = frontier[0][1]
        if hop >= 2:
            for item in frontier:
                target = item[1][-1]
                previous = result.best_by_target.get(target)
                if previous is None or (
                    -item[0], len(item[1]), item[1]
                ) < (-previous[0], len(previous[1]), previous[1]):
                    result.best_by_target[target] = item
    return result
