"""Тести пошуку шляху в лабіринті (варіант 9)."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence

import pytest

from algorithms import (
    Pos,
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

FINDERS: list[Finder] = [
    find_path_dfs_recursive,
    find_path_dfs_iterative,
    find_path_bfs,
]

SOLVABLE = (
    "S..#.",
    ".#.#.",
    ".#...",
    ".###.",
    "...#E",
)

UNSOLVABLE = (
    "S.#..",
    "..#..",
    "###..",
    "....E",
)


@pytest.mark.parametrize("finder", FINDERS)
def test_finds_valid_path(finder: Finder) -> None:
    path = finder(SOLVABLE)
    assert path is not None
    assert path[0] == (0, 0)
    assert path[-1] == (4, 4)
    assert is_valid_path(SOLVABLE, path)


@pytest.mark.parametrize("finder", FINDERS)
def test_no_path_returns_none(finder: Finder) -> None:
    assert finder(UNSOLVABLE) is None


@pytest.mark.parametrize("finder", FINDERS)
def test_adjacent_start_and_end(finder: Finder) -> None:
    assert finder(("SE",)) == [(0, 0), (0, 1)]


@pytest.mark.parametrize("finder", FINDERS)
def test_invalid_mazes_raise(finder: Finder) -> None:
    with pytest.raises(ValueError):
        finder(())
    with pytest.raises(ValueError):
        finder(("S..", ".#"))  # непрямокутний
    with pytest.raises(ValueError):
        finder(("...", "..E"))  # немає S
    with pytest.raises(ValueError):
        finder(("S..", "..."))  # немає E


@pytest.mark.parametrize("finder", FINDERS)
def test_input_is_not_mutated(finder: Finder) -> None:
    as_list = list(SOLVABLE)
    snapshot = list(as_list)
    path = finder(as_list)
    assert path is not None
    assert as_list == snapshot


def test_render_path_does_not_mutate_and_marks_cells() -> None:
    path = find_path_bfs(SOLVABLE)
    assert path is not None
    rendered = render_path(SOLVABLE, path)
    assert SOLVABLE[0] == "S..#."
    assert rendered[0] == "S**#."
    assert rendered[-1] == "...#E"


def test_bfs_is_shortest() -> None:
    open_grid = make_open_grid(5)
    path = find_path_bfs(open_grid)
    assert path is not None
    assert len(path) == 2 * 5 - 1
    for finder in (find_path_dfs_recursive, find_path_dfs_iterative):
        other = finder(open_grid)
        assert other is not None
        assert len(other) >= len(path)


def test_is_valid_path_rejects_bad_paths() -> None:
    assert not is_valid_path(SOLVABLE, [])
    assert not is_valid_path(SOLVABLE, [(0, 0), (4, 4)])  # стрибок
    assert not is_valid_path(SOLVABLE, [(0, 0), (1, 0), (1, 1)])  # стіна
    assert not is_valid_path(SOLVABLE, [(0, 0), (0, 1), (0, 0)])  # повтор


def test_iterative_handles_deep_corridor() -> None:
    corridor = make_corridor(5000)
    for finder in (find_path_dfs_iterative, find_path_bfs):
        path = finder(corridor)
        assert path is not None
        assert len(path) == 5000


def test_recursive_hits_recursion_limit_on_deep_corridor() -> None:
    corridor = make_corridor(sys.getrecursionlimit() * 3)
    with pytest.raises(RecursionError):
        find_path_dfs_recursive(corridor)
    # ітеративна версія на тій самій карті працює
    assert find_path_dfs_iterative(corridor) is not None


@pytest.mark.parametrize("seed", range(30))
def test_algorithms_agree_on_random_mazes(seed: int) -> None:
    maze = random_maze(10, 10, 0.3, seed)
    results = [finder(maze) for finder in FINDERS]
    found = [r is not None for r in results]
    assert all(found) or not any(found)
    shortest = results[2]
    for path in results:
        if path is not None:
            assert is_valid_path(maze, path)
            assert shortest is not None
            assert len(path) >= len(shortest)
