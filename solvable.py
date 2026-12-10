import random
from ui import Card, SUITS


def _clone_deck_cards(cards):
  return [Card(c.suit, c.rank, c.face_up) for c in cards]


# ---------------------------------------------------------------------------
# 1. KLONDIKE-RATKAISIJA JA GENERAATTORI
# ---------------------------------------------------------------------------
def _solve_klondike(tableau, stock, draw_count, allow_any_king_slot):
  """Nopea syvyyshaku, joka tarkistaa onko Klondike-jako läpäistävissä."""
  visited = set()
  max_nodes = 4500
  nodes = 0

  # Tilamuoto: (foundations_tuple, tableau_tuple, stock_tuple, waste_tuple)
  init_found = (0, 0, 0, 0)
  suit_idx = {"♠": 0, "♥": 1, "♦": 2, "♣": 3}

  init_tab = tuple(
      tuple((c.suit, c.rank, c.face_up) for c in col) for col in tableau
  )
  init_stock = tuple((c.suit, c.rank) for c in stock)
  init_waste = ()

  stack = [(init_found, init_tab, init_stock, init_waste)]

  while stack and nodes < max_nodes:
    found, tab, stk, wst = stack.pop()
    nodes += 1

    if sum(found) == 52:
      return True

    state_key = (found, tab, stk, wst)
    if state_key in visited:
      continue
    visited.add(state_key)

    # 1. Siirto kääntöpakasta maapinoon
    if wst:
      s, r = wst[-1]
      si = suit_idx[s]
      if found[si] == r - 1:
        nf = list(found)
        nf[si] = r
        stack.append((tuple(nf), tab, stk, wst[:-1]))
        continue

    # 2. Siirto sarakkeesta maapinoon
    moved_to_found = False
    for ci, col in enumerate(tab):
      if col and col[-1][2]:
        s, r, _ = col[-1]
        si = suit_idx[s]
        if found[si] == r - 1:
          nf = list(found)
          nf[si] = r
          nt = list(tab)
          ncol = list(col[:-1])
          if ncol and not ncol[-1][2]:
            ncol[-1] = (ncol[-1][0], ncol[-1][1], True)
          nt[ci] = tuple(ncol)
          stack.append((tuple(nf), tuple(nt), stk, wst))
          moved_to_found = True
          break
    if moved_to_found:
      continue

    # 3. Sarakkeiden väliset siirrot (jotka avaavat uuden kortin tai tyhjentävät sarakkeen)
    for ci, col in enumerate(tab):
      for ri, (s, r, up) in enumerate(col):
        if not up:
          continue
        if ri > 0 and col[ri - 1][2]:
          continue
        if ri == 0 and (r == 13 or allow_any_king_slot):
          continue
        c_red = s in ("♥", "♦")
        for di, dcol in enumerate(tab):
          if ci == di:
            continue
          can_place = False
          if not dcol:
            can_place = allow_any_king_slot or r == 13
          else:
            ds, dr, dup = dcol[-1]
            d_red = ds in ("♥", "♦")
            can_place = dup and (c_red != d_red) and (dr == r + 1)
          if can_place:
            nt = list(tab)
            scol = list(col[:ri])
            if scol and not scol[-1][2]:
              scol[-1] = (scol[-1][0], scol[-1][1], True)
            nt[ci] = tuple(scol)
            nt[di] = dcol + col[ri:]
            stack.append((found, tuple(nt), stk, wst))

    # 4. Kääntöpakasta sarakkeeseen
    if wst:
      s, r = wst[-1]
      c_red = s in ("♥", "♦")
      for di, dcol in enumerate(tab):
        can_place = False
        if not dcol:
          can_place = allow_any_king_slot or r == 13
        else:
          ds, dr, dup = dcol[-1]
          d_red = ds in ("♥", "♦")
          can_place = dup and (c_red != d_red) and (dr == r + 1)
        if can_place:
          nt = list(tab)
          nt[di] = dcol + ((s, r, True),)
          stack.append((found, tuple(nt), stk, wst[:-1]))

    # 5. Nosta pakasta tai käännä kääntöpakka
    if stk:
      n = min(draw_count, len(stk))
      drawn = stk[-n:]
      stack.append((found, tab, stk[:-n], wst + tuple(reversed(drawn))))
    elif wst:
      stack.append((found, tab, tuple(reversed(wst)), ()))

  return False


def generate_klondike_deal(difficulty, draw_count):
  """Palauttaa (tableau, stock) vaikeustason mukaan."""
  allow_any_slot = difficulty == "easy"
  for _ in range(120):
    deck = [Card(s, r) for s in SUITS for r in range(1, 14)]
    random.shuffle(deck)
    tableau = [[] for _ in range(7)]
    for i in range(7):
      for j in range(i + 1):
        c = deck.pop()
        if j == i:
          c.face_up = True
        tableau[i].append(c)
    stock = deck

    if difficulty == "hard":
      return tableau, stock

    if _solve_klondike(
        tableau, stock, draw_count, allow_any_king_slot=allow_any_slot
    ):
      return tableau, stock

  return tableau, stock


# ---------------------------------------------------------------------------
# 2. FREECELL-RATKAISIJA JA GENERAATTORI
# ---------------------------------------------------------------------------
def _solve_freecell(tableau, free_slot_count):
  visited = set()
  max_nodes = 4000
  nodes = 0
  suit_idx = {"♠": 0, "♥": 1, "♦": 2, "♣": 3}

  init_found = (0, 0, 0, 0)
  init_fc = tuple(None for _ in range(free_slot_count))
  init_tab = tuple(tuple((c.suit, c.rank) for c in col) for col in tableau)
  stack = [(init_found, init_fc, init_tab)]

  while stack and nodes < max_nodes:
    found, fc, tab = stack.pop()
    nodes += 1
    if sum(found) == 52:
      return True

    key = (found, fc, tab)
    if key in visited:
      continue
    visited.add(key)

    # Automaattinen turvallinen maapinosiirto
    moved_found = False
    for i, c in enumerate(fc):
      if c and found[suit_idx[c[0]]] == c[1] - 1:
        nf = list(found)
        nf[suit_idx[c[0]]] = c[1]
        nfc = list(fc)
        nfc[i] = None
        stack.append((tuple(nf), tuple(nfc), tab))
        moved_found = True
        break
    if moved_found:
      continue

    for ci, col in enumerate(tab):
      if col and found[suit_idx[col[-1][0]]] == col[-1][1] - 1:
        nf = list(found)
        nf[suit_idx[col[-1][0]]] = col[-1][1]
        nt = list(tab)
        nt[ci] = col[:-1]
        stack.append((tuple(nf), fc, tuple(nt)))
        moved_found = True
        break
    if moved_found:
      continue

    # Siirrot vapaista ruuduista sarakkeisiin
    for fi, c in enumerate(fc):
      if not c:
        continue
      c_red = c[0] in ("♥", "♦")
      for di, dcol in enumerate(tab):
        if not dcol or (
            (dcol[-1][0] in ("♥", "♦")) != c_red and dcol[-1][1] == c[1] + 1
        ):
          nfc = list(fc)
          nfc[fi] = None
          nt = list(tab)
          nt[di] = dcol + (c,)
          stack.append((found, tuple(nfc), tuple(nt)))

    # Sarakkeesta toiseen (yksittäinen kortti)
    for ci, col in enumerate(tab):
      if not col:
        continue
      c = col[-1]
      c_red = c[0] in ("♥", "♦")
      for di, dcol in enumerate(tab):
        if ci == di:
          continue
        if not dcol or (
            (dcol[-1][0] in ("♥", "♦")) != c_red and dcol[-1][1] == c[1] + 1
        ):
          nt = list(tab)
          nt[ci] = col[:-1]
          nt[di] = dcol + (c,)
          stack.append((found, fc, tuple(nt)))

    # Vapaaseen ruutuun
    empty_fi = next((i for i, x in enumerate(fc) if x is None), None)
    if empty_fi is not None:
      for ci, col in enumerate(tab):
        if len(col) > 1:
          nfc = list(fc)
          nfc[empty_fi] = col[-1]
          nt = list(tab)
          nt[ci] = col[:-1]
          stack.append((found, tuple(nfc), tuple(nt)))

  return False


def generate_freecell_deal(difficulty):
  """Palauttaa (tableau, freecells_count)."""
  fc_count = 5 if difficulty == "easy" else 4
  for _ in range(100):
    deck = [Card(s, r, face_up=True) for s in SUITS for r in range(1, 14)]
    random.shuffle(deck)
    tableau = [[] for _ in range(8)]
    for i, card in enumerate(deck):
      tableau[i % 8].append(card)

    if difficulty == "hard":
      return tableau, fc_count

    if _solve_freecell(tableau, fc_count):
      return tableau, fc_count

  return tableau, fc_count


# ---------------------------------------------------------------------------
# 3. TRIPEAKS-RATKAISIJA JA GENERAATTORI
# ---------------------------------------------------------------------------
def _solve_tripeaks(nodes_data, stock, waste_top):
  """Tarkistaa syvyyshaulla, pääseekö TriPeaks-pelin läpi."""
  children_map = [tuple(n["children"]) for n in nodes_data]
  ranks = tuple(n["card"].rank for n in nodes_data)
  stock_ranks = tuple(c.rank for c in stock)
  visited = set()
  max_steps = 5000
  steps = 0

  # bittimaski jäljellä olevista korteista (1 = jäljellä)
  init_mask = (1 << len(nodes_data)) - 1
  stack = [(init_mask, len(stock_ranks), waste_top.rank)]

  while stack and steps < max_steps:
    mask, stk_len, top_r = stack.pop()
    steps += 1
    if mask == 0:
      return True

    key = (mask, stk_len, top_r)
    if key in visited:
      continue
    visited.add(key)

    # Nosto pakasta
    if stk_len > 0:
      stack.append((mask, stk_len - 1, stock_ranks[stk_len - 1]))

    # Pelattavat vapaat kortit
    for i in range(len(nodes_data)):
      if not (mask & (1 << i)):
        continue
      if any(mask & (1 << ch) for ch in children_map[i]):
        continue
      diff = abs(ranks[i] - top_r)
      if diff == 1 or diff == 12:
        stack.append((mask & ~(1 << i), stk_len, ranks[i]))

  return False


def generate_tripeaks_deal(difficulty, build_layout_fn):
  """Rakentaa ja varmistaa TriPeaks-jaon."""
  for _ in range(150):
    deck = [Card(s, r) for s in SUITS for r in range(1, 14)]
    random.shuffle(deck)
    nodes, waste, stock = build_layout_fn(deck)
    if difficulty == "hard":
      return nodes, waste, stock
    if _solve_tripeaks(nodes, stock, waste[-1]):
      return nodes, waste, stock
  return nodes, waste, stock


# ---------------------------------------------------------------------------
# 4. PYRAMID-RATKAISIJA JA GENERAATTORI
# ---------------------------------------------------------------------------
def _solve_pyramid(pyramid, stock, allow_recycle):
  """Tarkistaa, onko Pyramid-peli läpäistävissä."""
  ranks = [pyramid[r][c].rank for r in range(7) for c in range(r + 1)]
  # Lapsi-indeksit 28 kortin listassa
  children = {}
  idx = 0
  for r in range(7):
    for c in range(r + 1):
      if r < 6:
        left = idx + r + 1
        children[idx] = (left, left + 1)
      else:
        children[idx] = ()
      idx += 1

  stk_init = tuple(c.rank for c in stock)
  visited = set()
  max_steps = 5000
  steps = 0

  init_mask = (1 << 28) - 1
  stack = [(init_mask, stk_init, (), 1 if allow_recycle else 0)]

  while stack and steps < max_steps:
    mask, stk, wst, recycles = stack.pop()
    steps += 1
    if mask == 0:
      return True

    key = (mask, stk, wst, recycles)
    if key in visited:
      continue
    visited.add(key)

    free = []
    for i in range(28):
      if (mask & (1 << i)) and not any(mask & (1 << ch) for ch in children[i]):
        free.append(("pyr", i, ranks[i]))
    if stk:
      free.append(("stk", 0, stk[-1]))
    if wst:
      free.append(("wst", 0, wst[-1]))

    # Kuninkaat
    for kind, i, r in free:
      if r == 13:
        if kind == "pyr":
          stack.append((mask & ~(1 << i), stk, wst, recycles))
        elif kind == "stk":
          stack.append((mask, stk[:-1], wst, recycles))
        else:
          stack.append((mask, stk, wst[:-1], recycles))

    # Parit = 13
    for a in range(len(free)):
      for b in range(a + 1, len(free)):
        if free[a][2] + free[b][2] == 13:
          nmask = mask
          nstk = stk
          nwst = wst
          for kind, i, _ in (free[a], free[b]):
            if kind == "pyr":
              nmask &= ~(1 << i)
            elif kind == "stk":
              nstk = nstk[:-1]
            else:
              nwst = nwst[:-1]
          stack.append((nmask, nstk, nwst, recycles))

    # Pakasta kääntö
    if stk:
      stack.append((mask, stk[:-1], wst + (stk[-1],), recycles))
    elif wst and recycles > 0:
      stack.append((mask, tuple(reversed(wst)), (), recycles - 1))

  return False


def generate_pyramid_deal(difficulty):
  allow_recycle = difficulty == "easy"
  for _ in range(150):
    deck = [Card(s, r, face_up=True) for s in SUITS for r in range(1, 14)]
    random.shuffle(deck)
    pyramid = []
    for r in range(7):
      pyramid.append([deck.pop() for _ in range(r + 1)])
    stock = deck
    if difficulty == "hard":
      return pyramid, stock
    if _solve_pyramid(pyramid, stock, allow_recycle):
      return pyramid, stock
  return pyramid, stock


# ---------------------------------------------------------------------------
# 5. SPIDER-GENERAATTORI (1, 2 TAI 4 MAATA + LÄPÄISTÄVÄ RAKENNE)
# ---------------------------------------------------------------------------
def generate_spider_deal(difficulty):
  """
  Helppo: 1 maa (♠), järjestetty läpäistävä pakka.
  Normaali: 2 maata (♠, ♥), järjestetty läpäistävä pakka.
  Vaikea: 4 maata (♠, ♥, ♦, ♣), täysin satunnainen jako.
  """
  if difficulty == "easy":
    suits = ["♠"] * 8
  elif difficulty == "normal":
    suits = ["♠", "♥"] * 4
  else:
    suits = ["♠", "♥", "♦", "♣"] * 2

  if difficulty == "hard":
    deck = [Card(s, r) for s in suits for r in range(1, 14)]
    random.shuffle(deck)
    tableau = [[] for _ in range(10)]
    for i in range(54):
      c = deck.pop()
      if i >= 44:
        c.face_up = True
      tableau[i % 10].append(c)
    return tableau, deck

  # Helppo ja Normaali: luodaan 8 valmista K->A -sarjaa ja pilkotaan ne
  # siististi sarakkeisiin ja jakopakkaan siten, että peli on aina ratkaistavissa
  runs = []
  for s in suits:
    runs.append([Card(s, r) for r in range(13, 0, -1)])
  random.shuffle(runs)

  # Jaetaan jokainen 13 kortin sarja 2-3 osaan, jotta pinoihin syntyy luonnollista pelattavaa
  chunks = []
  for run in runs:
    cut1 = random.randint(4, 6)
    cut2 = random.randint(8, 10)
    chunks.append(run[:cut1])
    chunks.append(run[cut1:cut2])
    chunks.append(run[cut2:])

  random.shuffle(chunks)
  flat = [c for ch in chunks for c in ch]

  tableau = [[] for _ in range(10)]
  for i in range(54):
    c = flat[i]
    c.face_up = i >= 44
    tableau[i % 10].append(c)

  stock = flat[54:]
  for c in stock:
    c.face_up = False
  return tableau, stock