"""Оптимизированная трассировка ориентированных границ растровых компонент."""
from collections import defaultdict, deque
import numpy as np


def _direction(a, b):
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    if dx == 1:
        return 0
    if dy == 1:
        return 1
    if dx == -1:
        return 2
    return 3


def _signed_area(points):
    n = len(points)
    total = 0
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        total += x1 * y2 - x2 * y1
    return 0.5 * total


def _compact_ring(points, sides):
    """Удаляет коллинеарные вершины; возвращает соответствующие стороны рёбер."""
    n = len(points)
    if n <= 3:
        return list(points), list(sides)
    keep = []
    for i, p in enumerate(points):
        prev = points[i - 1]
        nxt = points[(i + 1) % n]
        cross = (p[0] - prev[0]) * (nxt[1] - p[1]) - (p[1] - prev[1]) * (nxt[0] - p[0])
        if cross != 0:
            keep.append(i)
    m = len(keep)
    if m < 3:
        return [], []
    compact = [points[i] for i in keep]
    compact_sides = []
    for j in range(m):
        start_index = keep[j]
        end_index = keep[(j + 1) % m]
        s_set = set()
        i = start_index
        while i != end_index:
            s_set.add(sides[i])
            i = (i + 1) % n
        compact_sides.append(tuple(sorted(s_set)))
    return compact, compact_sides


def trace_contours(component_labels):
    """Возвращает замкнутые контуры всех компонент."""
    a = np.asarray(component_labels)
    if a.ndim != 2:
        raise ValueError("component_labels must be 2D")
    h, w = a.shape
    if h == 0 or w == 0:
        return []

    by_component = defaultdict(list)
    active = a >= 0

    # 1) Верхнее ребро (x, y) -> (x+1, y)
    top_diff = active.copy()
    if h > 1:
        top_diff[1:, :] &= a[1:, :] != a[:-1, :]
    ty, tx = np.nonzero(top_diff)
    for y, x in zip(ty.tolist(), tx.tolist()):
        cid = int(a[y, x])
        neighbor = int(a[y - 1, x]) if y > 0 else -1
        by_component[cid].append(((x, y), (x + 1, y), neighbor))

    del top_diff, ty, tx

    # 2) Правое ребро (x+1, y) -> (x+1, y+1)
    right_diff = active.copy()
    if w > 1:
        right_diff[:, :-1] &= a[:, :-1] != a[:, 1:]
    ry, rx = np.nonzero(right_diff)
    for y, x in zip(ry.tolist(), rx.tolist()):
        cid = int(a[y, x])
        neighbor = int(a[y, x + 1]) if x + 1 < w else -1
        by_component[cid].append(((x + 1, y), (x + 1, y + 1), neighbor))

    del right_diff, ry, rx

    # 3) Нижнее ребро (x+1, y+1) -> (x, y+1)
    bot_diff = active.copy()
    if h > 1:
        bot_diff[:-1, :] &= a[:-1, :] != a[1:, :]
    by_idx, bx_idx = np.nonzero(bot_diff)
    for y, x in zip(by_idx.tolist(), bx_idx.tolist()):
        cid = int(a[y, x])
        neighbor = int(a[y + 1, x]) if y + 1 < h else -1
        by_component[cid].append(((x + 1, y + 1), (x, y + 1), neighbor))

    del bot_diff, by_idx, bx_idx

    # 4) Левое ребро (x, y+1) -> (x, y)
    left_diff = active.copy()
    if w > 1:
        left_diff[:, 1:] &= a[:, 1:] != a[:, :-1]
    ly, lx = np.nonzero(left_diff)
    for y, x in zip(ly.tolist(), lx.tolist()):
        cid = int(a[y, x])
        neighbor = int(a[y, x - 1]) if x > 0 else -1
        by_component[cid].append(((x, y + 1), (x, y), neighbor))

    del left_diff, ly, lx, active
    result = []
    priority = (1, 0, 3, 2)

    for cid in sorted(by_component):
        edges = by_component[cid]
        n_edges = len(edges)
        if n_edges < 3:
            continue

        outgoing = defaultdict(deque)
        for edge_index, (start, _, _) in enumerate(edges):
            outgoing[start].append(edge_index)

        unused = [True] * n_edges
        cursor = 0

        while cursor < n_edges:
            if not unused[cursor]:
                cursor += 1
                continue
            first = cursor
            start = edges[first][0]
            current = first
            raw_points = [start]
            raw_sides = []
            closed = False

            for _ in range(n_edges + 1):
                if not unused[current]:
                    break
                unused[current] = False
                p, q, other = edges[current]
                raw_sides.append(other)
                raw_points.append(q)
                if q == start:
                    closed = True
                    break

                incoming = _direction(p, q)
                q_list = outgoing.get(q)
                if not q_list:
                    break

                best_idx = None
                best_key = None
                for idx in q_list:
                    if not unused[idx]:
                        continue
                    ep, eq, eother = edges[idx]
                    turn = priority[(_direction(ep, eq) - incoming) & 3]
                    key = (turn, eq, eother)
                    if best_key is None or key < best_key:
                        best_key = key
                        best_idx = idx

                if best_idx is None:
                    break
                current = best_idx

            if not closed or len(raw_points) < 4:
                continue

            ring = raw_points[:-1]
            area = _signed_area(ring)
            if abs(area) < 1e-9:
                continue
            points, other_sides = _compact_ring(ring, raw_sides)
            if len(points) < 3:
                continue
            result.append({
                "component_id": int(cid),
                "points": points,
                "closed": True,
                "other_sides": other_sides,
                "edge_other_sides": raw_sides,
                "is_hole": area < 0,
                "signed_area": area,
            })

    return result
