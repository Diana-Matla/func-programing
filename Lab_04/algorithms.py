from __future__ import annotations

import random
from collections import deque
from collections.abc import Iterator, Sequence
from functools import lru_cache

Maze = tuple[str, ...]
Pos = tuple[int, int]

WALL = "#"
OPEN = "."
START = "S"
END = "E"
PATH_MARK = "*"


DIRECTIONS: tuple[Pos, ...] = ((-1, 0), (0, 1), (1, 0), (0, -1))


def normalize(maze: Sequence[str]) -> Maze:
    rows = tuple(maze)
    if not rows:
        raise ValueError("лабіринт порожній")
    width = len(rows[0])
    if width == 0 or any(len(row) != width for row in rows):
        raise ValueError("лабіринт має бути непорожнім прямокутником")
    return rows


def find_symbol(maze: Maze, symbol: str) -> Pos:
    for r, row in enumerate(maze):
        c = row.find(symbol)
        if c != -1:
            return (r, c)
    raise ValueError(f"у лабіринті немає символу {symbol!r}")


def neighbors(maze: Maze, pos: Pos) -> Iterator[Pos]:
    r, c = pos
    for dr, dc in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < len(maze) and 0 <= nc < len(maze[0]):
            if maze[nr][nc] != WALL:
                yield (nr, nc)


def is_valid_path(maze: Sequence[str], path: Sequence[Pos]) -> bool:
    m = normalize(maze)
    if not path or path[0] != find_symbol(m, START):
        return False
    if path[-1] != find_symbol(m, END) or len(set(path)) != len(path):
        return False
    for (r1, c1), (r2, c2) in zip(path, path[1:], strict=False):
        if abs(r1 - r2) + abs(c1 - c2) != 1:
            return False
    return all(
        0 <= r < len(m) and 0 <= c < len(m[0]) and m[r][c] != WALL for r, c in path
    )


def render_path(maze: Sequence[str], path: Sequence[Pos]) -> list[str]:
    m = normalize(maze)
    inner = set(path[1:-1])
    return [
        "".join(PATH_MARK if (r, c) in inner else ch for c, ch in enumerate(row))
        for r, row in enumerate(m)
    ]


def _dfs(
    maze: Maze, pos: Pos, end: Pos, visited: frozenset[Pos]
) -> tuple[tuple[Pos, ...] | None, frozenset[Pos]]:
    if pos == end:
        return (pos,), visited
    visited = visited | {pos}
    for nxt in neighbors(maze, pos):
        if nxt in visited:
            continue
        sub, visited = _dfs(maze, nxt, end, visited)
        if sub is not None:
            return (pos, *sub), visited
    return None, visited


def find_path_dfs_recursive(maze: Sequence[str]) -> list[Pos] | None:
    m = normalize(maze)
    path, _ = _dfs(m, find_symbol(m, START), find_symbol(m, END), frozenset())
    return None if path is None else list(path)


def _reconstruct(parent: dict[Pos, Pos | None], end: Pos) -> list[Pos]:
    path: list[Pos] = []
    node: Pos | None = end
    while node is not None:
        path.append(node)
        node = parent[node]
    path.reverse()
    return path


def find_path_dfs_iterative(maze: Sequence[str]) -> list[Pos] | None:
    m = normalize(maze)
    start, end = find_symbol(m, START), find_symbol(m, END)
    parent: dict[Pos, Pos | None] = {start: None}
    stack: list[Pos] = [start]
    while stack:
        cur = stack.pop()
        if cur == end:
            return _reconstruct(parent, end)
        # reversed, щоб перший сусід оброблявся першим (як у рекурсії)
        for nxt in reversed(list(neighbors(m, cur))):
            if nxt not in parent:
                parent[nxt] = cur
                stack.append(nxt)
    return None


def find_path_bfs(maze: Sequence[str]) -> list[Pos] | None:
    m = normalize(maze)
    start, end = find_symbol(m, START), find_symbol(m, END)
    parent: dict[Pos, Pos | None] = {start: None}
    queue: deque[Pos] = deque([start])
    while queue:
        cur = queue.popleft()
        if cur == end:
            return _reconstruct(parent, end)
        for nxt in neighbors(m, cur):
            if nxt not in parent:
                parent[nxt] = cur
                queue.append(nxt)
    return None


@lru_cache(maxsize=None)  # noqa: UP033
def count_paths_from(maze: Maze, r: int, c: int) -> int:
    if r >= len(maze) or c >= len(maze[0]) or maze[r][c] == WALL:
        return 0
    if maze[r][c] == END:
        return 1
    return count_paths_from(maze, r + 1, c) + count_paths_from(maze, r, c + 1)


def count_paths_naive_from(maze: Maze, r: int, c: int) -> int:
    if r >= len(maze) or c >= len(maze[0]) or maze[r][c] == WALL:
        return 0
    if maze[r][c] == END:
        return 1
    return count_paths_naive_from(maze, r + 1, c) + count_paths_naive_from(
        maze, r, c + 1
    )


def count_paths(maze: Sequence[str]) -> int:
    m = normalize(maze)
    r, c = find_symbol(m, START)
    return count_paths_from(m, r, c)


def count_paths_naive(maze: Sequence[str]) -> int:
    m = normalize(maze)
    r, c = find_symbol(m, START)
    return count_paths_naive_from(m, r, c)


def make_open_grid(n: int) -> Maze:
    if n < 2:
        raise ValueError("n має бути не менше 2")
    rows = [OPEN * n for _ in range(n)]
    rows[0] = START + rows[0][1:]
    rows[-1] = rows[-1][:-1] + END
    return tuple(rows)


def make_corridor(length: int) -> Maze:
    if length < 2:
        raise ValueError("length має бути не менше 2")
    return (START + OPEN * (length - 2) + END,)


def random_maze(rows: int, cols: int, wall_prob: float, seed: int) -> Maze:
    if rows * cols < 2:
        raise ValueError("лабіринт замалий")
    rng = random.Random(seed)
    grid = [
        [WALL if rng.random() < wall_prob else OPEN for _ in range(cols)]
        for _ in range(rows)
    ]
    grid[0][0] = START
    grid[-1][-1] = END
    return tuple("".join(row) for row in grid)
