"""Chat ichida o'ynaladigan o'yinlar. Holat serverda saqlanadi, mina joylari foydalanuvchiga ko'rinmaydi."""
import secrets

rng = secrets.SystemRandom()
SIZE, MINES = 6, 6
SAFE = SIZE * SIZE - MINES
LINES = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))


def new(game: str) -> dict:
    if game == "mines":
        return {"mines": [], "open": [], "over": None}
    return {"cells": [0] * 9, "over": None}


def _around(k: int) -> list[int]:
    r, c = divmod(k, SIZE)
    return [y * SIZE + x for y in range(max(0, r - 1), min(SIZE, r + 2))
            for x in range(max(0, c - 1), min(SIZE, c + 2)) if y * SIZE + x != k]


def near(state: dict, k: int) -> int:
    return sum(n in state["mines"] for n in _around(k))


def press_mines(state: dict, k: int) -> bool:
    """True - holat o'zgardi."""
    if state["over"] or not 0 <= k < SIZE * SIZE or k in state["open"]:
        return False
    if not state["mines"]:          # birinchi bosish hech qachon minaga tushmaydi
        free = [i for i in range(SIZE * SIZE) if i != k and i not in _around(k)]
        state["mines"] = rng.sample(free, MINES)
    if k in state["mines"]:
        state["over"] = "lose"
        return True
    stack = [k]
    while stack:
        cell = stack.pop()
        if cell in state["open"]:
            continue
        state["open"].append(cell)
        if not near(state, cell):
            stack += [n for n in _around(cell) if n not in state["open"]]
    if len(state["open"]) >= SAFE:
        state["over"] = "win"
    return True


def winner(cells: list) -> int:
    return next((cells[a] for a, b, c in LINES if cells[a] and cells[a] == cells[b] == cells[c]), 0)


def _bot_move(cells: list) -> int:
    free = [i for i, v in enumerate(cells) if not v]
    for player, chance in ((2, 1.0), (1, 0.75)):    # yutish, keyin (ko'pincha) to'sish
        if rng.random() > chance:
            continue
        for i in free:
            trial = cells[:]
            trial[i] = player
            if winner(trial) == player:
                return i
    if 4 in free and rng.random() < 0.5:
        return 4
    return rng.choice(free)


def press_xo(state: dict, k: int) -> bool:
    cells = state["cells"]
    if state["over"] or not 0 <= k < 9 or cells[k]:
        return False
    cells[k] = 1
    if winner(cells) != 1 and 0 in cells:
        cells[_bot_move(cells)] = 2
    who = winner(cells)
    if who:
        state["over"] = "win" if who == 1 else "lose"
    elif 0 not in cells:
        state["over"] = "draw"
    return True


def press(game: str, state: dict, k: int) -> bool:
    return press_mines(state, k) if game == "mines" else press_xo(state, k)


def score(game: str, state: dict) -> int:
    if game == "mines":
        return len(state["open"])
    return 1 if state["over"] == "win" else 0
