from __future__ import annotations

import sys
import time
from collections.abc import Callable, Sequence
from functools import partial

from algorithms import (
    Maze,
    Pos,
    count_paths,
    count_paths_from,
    count_paths_naive,
    find_path_bfs,
    find_path_dfs_iterative,
    find_path_dfs_recursive,
    is_valid_path,
    make_corridor,
    make_open_grid,
    random_maze,
    render_path,
)

Finder = Callable[[Sequence[str]], list[Pos] | None]


def best_time(fn: Callable[[], object], repeat: int = 3) -> float:
    best = float("inf")
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best


def _cold_count(maze: Maze) -> int:
    count_paths_from.cache_clear()
    return count_paths(maze)


def demo_paths() -> None:
    print("=== 1. Пошук шляху: рекурсивний DFS, ітеративний DFS, BFS ===")
    maze: Maze = (
        "S..#.",
        ".#.#.",
        ".#...",
        ".###.",
        "...#E",
    )
    print("Лабіринт:")
    print("\n".join(maze))
    finders: dict[str, Finder] = {
        "DFS рекурсивний": find_path_dfs_recursive,
        "DFS ітеративний": find_path_dfs_iterative,
        "BFS": find_path_bfs,
    }
    for name, finder in finders.items():
        path = finder(maze)
        if path is None:
            print(f"{name}: шляху немає")
        else:
            ok = is_valid_path(maze, path)
            print(f"{name}: {len(path)} клітинок, коректний: {ok}")
    path = find_path_dfs_recursive(maze)
    if path is not None:
        print("Шлях (*):")
        print("\n".join(render_path(maze, path)))
    print("Вхідна карта не змінилась:", maze[0] == "S..#.")


def demo_recursion_limit() -> None:
    print("\n=== 2. Ліміт рекурсії та відсутність TCO ===")
    limit = sys.getrecursionlimit()
    print(f"sys.getrecursionlimit() = {limit}")
    corridor = make_corridor(limit * 5)
    print(f"Коридор довжиною {len(corridor[0])} клітинок")
    try:
        find_path_dfs_recursive(corridor)
        print("Рекурсивний DFS: впорався")
    except RecursionError:
        print("Рекурсивний DFS: RecursionError (стек вичерпано)")
    path = find_path_dfs_iterative(corridor)
    print(f"Ітеративний DFS: шлях з {0 if path is None else len(path)} клітинок")
    print("Висновок: на глибоких картах безпечніша ітерація зі своїм стеком.")


def demo_memoization() -> None:
    print("\n=== 3. Мемоізація (lru_cache): шляхи вправо/вниз ===")
    print(f"{'n':>3} {'шляхів':>10} {'без кешу, мс':>14} {'з кешем, мс':>13}")
    for n in (6, 8, 10, 12):
        grid = make_open_grid(n)
        naive = best_time(partial(count_paths_naive, grid), repeat=1)
        fast = best_time(partial(_cold_count, grid))
        total = count_paths(grid)
        print(f"{n:>3} {total:>10} {naive * 1000:>14.3f} {fast * 1000:>13.3f}")
    count_paths_from.cache_clear()
    count_paths(make_open_grid(12))
    print("cache_info після n=12:", count_paths_from.cache_info())
    count_paths_from.cache_clear()
    print("cache_info після cache_clear():", count_paths_from.cache_info())


def demo_benchmark() -> None:
    print("\n=== 4. Порівняння DFS (рекурсія), DFS (ітерація), BFS ===")
    maze = random_maze(20, 20, 0.2, seed=1)
    for seed in range(100):
        maze = random_maze(20, 20, 0.2, seed=seed)
        if find_path_bfs(maze) is not None:
            break
    print(f"{'алгоритм':<18} {'час, мс':>9} {'довжина шляху':>14}")
    rows: list[tuple[str, Finder]] = [
        ("DFS рекурсивний", find_path_dfs_recursive),
        ("DFS ітеративний", find_path_dfs_iterative),
        ("BFS", find_path_bfs),
    ]
    for name, finder in rows:
        elapsed = best_time(partial(finder, maze))
        found = finder(maze)
        length = "-" if found is None else str(len(found))
        print(f"{name:<18} {elapsed * 1000:>9.3f} {length:>14}")
    print("BFS гарантує найкоротший шлях; DFS - будь-який знайдений.")


def main() -> None:
    demo_paths()
    demo_recursion_limit()
    demo_memoization()
    demo_benchmark()


if __name__ == "__main__":
    main()
