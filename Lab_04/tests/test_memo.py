"""Тести мемоізованого підрахунку шляхів (lru_cache)."""

from __future__ import annotations

import pytest

from algorithms import (
    count_paths,
    count_paths_from,
    count_paths_naive,
    make_open_grid,
    random_maze,
)


def test_open_grid_counts_are_binomial() -> None:
    assert count_paths(make_open_grid(2)) == 2
    assert count_paths(make_open_grid(3)) == 6
    assert count_paths(make_open_grid(4)) == 20


def test_walls_reduce_count() -> None:
    maze = ("S.#", "...", "#.E")
    assert count_paths(maze) == 4
    assert count_paths(("S#", "#E")) == 0


@pytest.mark.parametrize("n", range(2, 9))
def test_cached_matches_naive(n: int) -> None:
    grid = make_open_grid(n)
    assert count_paths(grid) == count_paths_naive(grid)


@pytest.mark.parametrize("seed", range(10))
def test_cached_matches_naive_on_random(seed: int) -> None:
    maze = random_maze(6, 6, 0.25, seed)
    assert count_paths(maze) == count_paths_naive(maze)


def test_cache_info_and_cache_clear() -> None:
    count_paths_from.cache_clear()
    assert count_paths_from.cache_info().currsize == 0

    assert count_paths(make_open_grid(8)) == 3432
    info = count_paths_from.cache_info()
    assert info.hits > 0  # повторні підзадачі беруться з кешу
    assert info.misses == info.currsize

    count_paths_from.cache_clear()
    cleared = count_paths_from.cache_info()
    assert (cleared.hits, cleared.misses, cleared.currsize) == (0, 0, 0)


def test_input_is_not_mutated() -> None:
    maze = ["S..", "...", "..E"]
    snapshot = list(maze)
    assert count_paths(maze) == 6
    assert maze == snapshot
