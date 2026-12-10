import copy
import random
import time
import pygame
from ui import (
    BG_COLOR,
    BG_DARK,
    CARD_H,
    CARD_W,
    HINT_HIGHLIGHT,
    RANKS,
    SUIT_SYMBOLS,
    SUITS,
    Button,
    Card,
)


class FreeCellGame:

  def __init__(self, renderer, settings, back_callback):
    self.ui = renderer
    self.settings = settings
    self.back_callback = back_callback
    t = self.ui.translator.get
    self.btn_menu = Button(14, 674, 108, 36, t("menu_btn"))
    self.btn_auto = Button(
        482,
        674,
        102,
        36,
        t("collect_btn"),
        bg=(210, 145, 25),
        hover_bg=(235, 165, 35),
    )
    self.btn_hint = Button(
        592,
        674,
        102,
        36,
        t("hint_btn"),
        bg=(35, 130, 75),
        hover_bg=(48, 165, 95),
    )
    self.btn_undo = Button(
        702,
        674,
        118,
        36,
        t("undo_btn"),
        bg=(165, 115, 25),
        hover_bg=(195, 140, 35),
    )
    self.btn_new = Button(
        828,
        674,
        138,
        36,
        t("new_game"),
        bg=(28, 78, 158),
        hover_bg=(40, 100, 195),
    )
    self.end_buttons = (None, None, None)
    self.new_game()

  def _generate_solvable_deck(self, difficulty):
    """Generoi läpäistävän FreeCell-jaon ja varmistaa sen ratkaisijalla."""
    max_attempts = 100 if difficulty == "easy" else 50
    best_deck = None
    best_score = -999

    for _ in range(max_attempts):
      deck = [Card(s, r, True) for s in SUITS for r in RANKS]
      random.shuffle(deck)
      if self._simulate_solvable(deck, difficulty):
        return deck

      cols = [[] for _ in range(8)]
      for idx, c in enumerate(deck):
        cols[idx % 8].append(c)
      sc = sum(
          (14 - c.rank) * (row + 1)
          for col in cols
          for row, c in enumerate(col)
      )
      if sc > best_score:
        best_score = sc
        best_deck = deck

    return best_deck

  def _simulate_solvable(self, deck, difficulty):
    cols = [[] for _ in range(8)]
    for idx, c in enumerate(deck):
      cols[idx % 8].append(Card(c.suit, c.rank, True))
    free = [None] * 4
    found = {s: [] for s in SUITS}

    for _ in range(380):
      if sum(len(f) for f in found.values()) == 52:
        return True

      progressed = False

      for i in range(4):
        c = free[i]
        if c:
          req = 1 if not found[c.suit] else found[c.suit][-1].rank + 1
          if c.rank == req:
            found[c.suit].append(c)
            free[i] = None
            progressed = True
            break
      if progressed:
        continue

      for col in cols:
        if col:
          c = col[-1]
          req = 1 if not found[c.suit] else found[c.suit][-1].rank + 1
          if c.rank == req:
            found[c.suit].append(col.pop())
            progressed = True
            break
      if progressed:
        continue

      for s_i, col in enumerate(cols):
        if not col:
          continue
        c = col[-1]
        for t_i, t_col in enumerate(cols):
          if s_i == t_i or not t_col:
            continue
          top = t_col[-1]
          if top.color != c.color and c.rank == top.rank - 1:
            if len(col) == 1 or col[-2].color != c.color or col[-2].rank != c.rank + 1:
              t_col.append(col.pop())
              progressed = True
              break
        if progressed:
          break
      if progressed:
        continue

      for i in range(4):
        c = free[i]
        if not c:
          continue
        for t_col in cols:
          if not t_col:
            t_col.append(c)
            free[i] = None
            progressed = True
            break
          top = t_col[-1]
          if top.color != c.color and c.rank == top.rank - 1:
            t_col.append(c)
            free[i] = None
            progressed = True
            break
        if progressed:
          break
      if progressed:
        continue

      if None in free:
        slot = free.index(None)
        best_col = max(
            (c for c in cols if len(c) > 1),
            key=lambda c: c[-1].rank - c[-2].rank,
            default=None,
        )
        if best_col:
          free[slot] = best_col.pop()
          progressed = True

      if not progressed:
        break

    threshold = 52 if difficulty == "easy" else 40
    return sum(len(f) for f in found.values()) >= threshold

  def new_game(self):
    diff = self.settings.difficulty
    if diff in ("easy", "normal"):
      deck = self._generate_solvable_deck(diff)
    else:
      deck = [Card(s, r, True) for s in SUITS for r in RANKS]
      random.shuffle(deck)

    self.columns = [[] for _ in range(8)]
    for idx, card in enumerate(deck):
      self.columns[idx % 8].append(card)

    self.freecells = [None] * 4
    self.foundations = {s: [] for s in SUITS}
    self.score = 0
    self.moves = 0
    self.won = False
    self.game_over = False
    self.start_time = time.time()
    self.elapsed_seconds = 0
    self.ui.victory_cascade.stop()

    self.history = []
    self.btn_undo.enabled = False

    self.dragging = None
    self.drag_offset = (0, 0)
    self.drag_start_pos = (0, 0)
    self.has_dragged = False
    self.selected = None  # (moving_cards, src_type, src_idx)
    self.last_click_time = 0
    self.last_click_card = None
    self.hint_data = None
    self.auto_completing = False

  def save_state(self):
    state = (
        copy.deepcopy(self.columns),
        copy.deepcopy(self.freecells),
        copy.deepcopy(self.foundations),
        self.score,
        self.moves,
    )
    self.history.append(state)
    self.btn_undo.enabled = True

  def undo(self):
    if not self.history:
      return
    (
        self.columns,
        self.freecells,
        self.foundations,
        self.score,
        self.moves,
    ) = self.history.pop()
    self.btn_undo.enabled = len(self.history) > 0
    self.selected = None
    self.dragging = None
    self.hint_data = None
    self.auto_completing = False
    self.won = False
    self.game_over = False
    self.ui.victory_cascade.stop()

  def check_win(self):
    if sum(len(f) for f in self.foundations.values()) == 52:
      self.won = True
      self.auto_completing = False
      return True
    return False

  def is_game_over(self):
    if self.won or self.auto_completing:
      return False
    return self.find_available_move() is None

  def can_auto_complete(self):
    if self.won:
      return False
    remaining = sum(len(c) for c in self.columns) + sum(
        1 for f in self.freecells if f is not None
    )
    if remaining == 0:
      return False
    for col in self.columns:
      for i in range(len(col) - 1):
        if col[i].rank < col[i + 1].rank:
          return False
    return True

  def step_auto_complete(self):
    for i in range(4):
      card = self.freecells[i]
      if card and self.can_move_to_foundation(card):
        self.foundations[card.suit].append(card)
        self.freecells[i] = None
        self.score += 10
        self.moves += 1
        self.check_win()
        return

    for col in self.columns:
      if col:
        card = col[-1]
        if self.can_move_to_foundation(card):
          self.foundations[card.suit].append(col.pop())
          self.score += 10
          self.moves += 1
          self.check_win()
          return
    self.auto_completing = False

  def max_movable_cards(self, target_is_empty_col=False):
    empty_free = sum(1 for c in self.freecells if c is None)
    empty_cols = sum(1 for col in self.columns if len(col) == 0)
    if target_is_empty_col and empty_cols > 0:
      empty_cols -= 1
    return (1 + empty_free) * (2**empty_cols)

  def is_valid_sequence(self, cards):
    for i in range(len(cards) - 1):
      if (
          cards[i].color == cards[i + 1].color
          or cards[i].rank != cards[i + 1].rank + 1
      ):
        return False
    return True

  def can_move_to_foundation(self, card):
    pile = self.foundations[card.suit]
    if not pile:
      return card.rank == 1
    return card.rank == pile[-1].rank + 1

  def can_move_to_column(self, card, target_col_idx):
    col = self.columns[target_col_idx]
    if not col:
      return True
    top = col[-1]
    return top.color != card.color and card.rank == top.rank - 1

  def _execute_move_to_freecell(self, moving_cards, src_type, src_idx, fc_idx):
    if len(moving_cards) != 1 or self.freecells[fc_idx] is not None:
      return False
    self.save_state()
    self.freecells[fc_idx] = moving_cards[0]
    if src_type == "freecell":
      self.freecells[src_idx] = None
    elif src_type == "column":
      self.columns[src_idx].pop()
    self.moves += 1
    self.hint_data = None
    self.selected = None
    self.last_click_card = None
    if not self.check_win():
      self.game_over = self.is_game_over()
    return True

  def _execute_move_to_foundation(self, moving_cards, src_type, src_idx, suit):
    if len(moving_cards) != 1:
      return False
    card = moving_cards[0]
    if card.suit != suit or not self.can_move_to_foundation(card):
      return False
    self.save_state()
    self.foundations[suit].append(card)
    if src_type == "freecell":
      self.freecells[src_idx] = None
    elif src_type == "column":
      self.columns[src_idx].pop()
    self.score += 10
    self.moves += 1
    self.hint_data = None
    self.selected = None
    self.last_click_card = None
    if not self.check_win():
      self.game_over = self.is_game_over()
    return True

  def _execute_move_to_column(self, moving_cards, src_type, src_idx, t_col):
    if src_type == "column" and t_col == src_idx:
      return False
    is_empty = len(self.columns[t_col]) == 0
    if len(moving_cards) > self.max_movable_cards(is_empty):
      return False
    if not self.can_move_to_column(moving_cards[0], t_col):
      return False
    self.save_state()
    self.columns[t_col].extend(moving_cards)
    if src_type == "freecell":
      self.freecells[src_idx] = None
    elif src_type == "column":
      del self.columns[src_idx][-len(moving_cards) :]
    self.moves += 1
    self.hint_data = None
    self.selected = None
    self.last_click_card = None
    if not self.check_win():
      self.game_over = self.is_game_over()
    return True

  def find_available_move(self):
    t = self.ui.translator.get
    for i in range(4):
      card = self.freecells[i]
      if card and self.can_move_to_foundation(card):
        return {
            "card": card,
            "type": "foundation",
            "suit": card.suit,
            "text": t("hint_foundation", card=card),
        }

    for col in self.columns:
      if col and self.can_move_to_foundation(col[-1]):
        return {
            "card": col[-1],
            "type": "foundation",
            "suit": col[-1].suit,
            "text": t("hint_foundation", card=col[-1]),
        }

    for i in range(4):
      card = self.freecells[i]
      if card:
        for col_idx in range(8):
          if self.columns[col_idx] and self.can_move_to_column(card, col_idx):
            return {
                "card": card,
                "type": "column",
                "col": col_idx,
                "text": t("hint_column", card=card, col=col_idx + 1),
            }

    for src_idx, col in enumerate(self.columns):
      for idx in range(len(col)):
        seq = col[idx:]
        if self.is_valid_sequence(seq):
          card = seq[0]
          for dst_idx in range(8):
            if src_idx == dst_idx:
              continue
            is_empty = len(self.columns[dst_idx]) == 0
            if len(seq) <= self.max_movable_cards(is_empty):
              if self.can_move_to_column(card, dst_idx):
                if is_empty and idx == 0:
                  continue
                return {
                    "card": card,
                    "type": "column",
                    "col": dst_idx,
                    "text": t("hint_column", card=card, col=dst_idx + 1),
                }

    if None in self.freecells:
      for col in self.columns:
        if col:
          return {
              "card": col[-1],
              "type": "freecell",
              "text": t("hint_freecell", card=col[-1]),
          }

    return None

  def auto_move_card(self, card, src_type, src_idx):
    if self.can_move_to_foundation(card):
      return self._execute_move_to_foundation(
          [card], src_type, src_idx, card.suit
      )
    return False

  def handle_event(self, event):
    if self.won or self.game_over:
      if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        btn_new, btn_quit, btn_undo = self.end_buttons
        if btn_new and btn_new.is_clicked(event.pos):
          self.new_game()
          return
        if btn_quit and btn_quit.is_clicked(event.pos):
          self.ui.victory_cascade.stop()
          self.back_callback()
          return
        if btn_undo and btn_undo.is_clicked(event.pos):
          self.undo()
          return
      return

    # Oikea klikkaus (right click): siirrä klikattu kortti maapinoon jos mahdollista
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
      if self.auto_completing:
        return
      pos = event.pos
      for i in range(4):
        card = self.freecells[i]
        if card and card.rect.collidepoint(pos):
          self.auto_move_card(card, "freecell", i)
          return
      for col_idx, col in enumerate(self.columns):
        if col:
          top_c = col[-1]
          if top_c.rect.collidepoint(pos):
            self.auto_move_card(top_c, "column", col_idx)
            return
      return

    if event.type == pygame.MOUSEMOTION:
      if self.dragging and not self.has_dragged:
        dx = abs(event.pos[0] - self.drag_start_pos[0])
        dy = abs(event.pos[1] - self.drag_start_pos[1])
        if dx > 6 or dy > 6:
          self.has_dragged = True
      return

    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
      pos = event.pos
      now = pygame.time.get_ticks()

      if self.btn_menu.is_clicked(pos):
        self.back_callback()
        return
      if self.btn_new.is_clicked(pos):
        self.new_game()
        return
      if self.btn_undo.is_clicked(pos):
        self.undo()
        return
      if self.btn_hint.is_clicked(pos):
        self.hint_data = self.find_available_move()
        return
      if self.btn_auto.is_clicked(pos) and self.can_auto_complete():
        self.save_state()
        self.auto_completing = True
        self.selected = None
        self.hint_data = None
        return

      if self.auto_completing:
        return

      # 1. Tuplaklikkauksen tarkistus ENNEN valinta-/siirtologiikkaa
      for i in range(4):
        card = self.freecells[i]
        if card and card.rect.collidepoint(pos):
          if self.last_click_card == card and now - self.last_click_time < 500:
            self.last_click_card = None
            if self.auto_move_card(card, "freecell", i):
              return
          self.last_click_card = card
          self.last_click_time = now
          break

      for col_idx, col in enumerate(self.columns):
        if col:
          top_c = col[-1]
          if top_c.rect.collidepoint(pos):
            if self.last_click_card == top_c and now - self.last_click_time < 500:
              self.last_click_card = None
              if self.auto_move_card(top_c, "column", col_idx):
                return
            self.last_click_card = top_c
            self.last_click_time = now
            break

      # 2. Jos kortti/pino on jo valittuna, kokeile siirtoa klikattuun kohteeseen
      if self.selected:
        sel_cards, sel_src, sel_idx = self.selected

        # Apuruudut (FreeCells)
        for i in range(4):
          fc_rect = pygame.Rect(30 + i * 102, 22, CARD_W, CARD_H)
          if fc_rect.collidepoint(pos):
            if sel_src == "freecell" and sel_idx == i:
              self.selected = None
              return
            if self.freecells[i] is None:
              if self._execute_move_to_freecell(sel_cards, sel_src, sel_idx, i):
                return

        # Maapinot (Foundations)
        for i, suit in enumerate(SUITS):
          f_rect = pygame.Rect(550 + i * 102, 22, CARD_W, CARD_H)
          if f_rect.collidepoint(pos):
            if self._execute_move_to_foundation(
                sel_cards, sel_src, sel_idx, suit
            ):
              return
            self.selected = None
            return

        # Sarakkeet (Columns)
        for t_col in range(8):
          col = self.columns[t_col]
          col_rect = (
              pygame.Rect(45 + t_col * 114, 175, CARD_W, max(CARD_H, col[-1].rect.bottom - 175))
              if col
              else pygame.Rect(45 + t_col * 114, 175, CARD_W, CARD_H)
          )
          if col_rect.collidepoint(pos):
            if sel_src == "column" and t_col == sel_idx and sel_cards[0].rect.collidepoint(pos):
              self.selected = None
              return
            if self._execute_move_to_column(
                sel_cards, sel_src, sel_idx, t_col
            ):
              return

      # 3. Valitse kortti apuruudusta
      for i in range(4):
        card = self.freecells[i]
        if card and card.rect.collidepoint(pos):
          self.dragging = ([card], "freecell", i)
          self.drag_offset = (pos[0] - card.rect.x, pos[1] - card.rect.y)
          self.drag_start_pos = pos
          self.has_dragged = False
          return

      # 4. Valitse kortti tai pino sarakkeesta
      for col_idx, col in enumerate(self.columns):
        for card_idx in range(len(col) - 1, -1, -1):
          card = col[card_idx]
          if card.rect.collidepoint(pos):
            moving_cards = col[card_idx:]
            if self.is_valid_sequence(moving_cards) and len(
                moving_cards
            ) <= self.max_movable_cards(False):
              self.dragging = (moving_cards, "column", col_idx)
              self.drag_offset = (pos[0] - card.rect.x, pos[1] - card.rect.y)
              self.drag_start_pos = pos
              self.has_dragged = False
            return

      self.selected = None
      self.last_click_card = None

    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
      if not self.dragging:
        return

      moving_cards, src_type, src_idx = self.dragging

      if not self.has_dragged:
        if self.selected and self.selected[0][0] == moving_cards[0]:
          self.selected = None
        else:
          self.selected = (moving_cards, src_type, src_idx)
        self.dragging = None
        return

      first_card = moving_cards[0]
      drop_center = first_card.rect.center
      moved = False

      if len(moving_cards) == 1:
        for i in range(4):
          fc_rect = pygame.Rect(30 + i * 102, 22, CARD_W, CARD_H)
          if fc_rect.collidepoint(drop_center) and self._execute_move_to_freecell(
              moving_cards, src_type, src_idx, i
          ):
            moved = True
            break

      if not moved and len(moving_cards) == 1:
        for i, suit in enumerate(SUITS):
          f_rect = pygame.Rect(550 + i * 102, 22, CARD_W, CARD_H)
          if f_rect.collidepoint(drop_center) and self._execute_move_to_foundation(
              moving_cards, src_type, src_idx, suit
          ):
            moved = True
            break

      if not moved:
        for t_col in range(8):
          if src_type == "column" and t_col == src_idx:
            continue
          col = self.columns[t_col]
          target_rect = (
              col[-1].rect.inflate(15, 35)
              if col
              else pygame.Rect(45 + t_col * 114, 175, CARD_W, CARD_H + 50)
          )
          if target_rect.collidepoint(drop_center) and self._execute_move_to_column(
              moving_cards, src_type, src_idx, t_col
          ):
            moved = True
            break

      self.dragging = None
      self.has_dragged = False

  def draw(self, surface):
    if self.auto_completing and not self.won:
      self.step_auto_complete()

    if not self.won and not self.game_over:
      self.elapsed_seconds = time.time() - self.start_time

    surface.fill(BG_COLOR)
    mouse_pos = pygame.mouse.get_pos()

    hint_card = self.hint_data["card"] if self.hint_data else None
    hint_type = self.hint_data["type"] if self.hint_data else None
    selected_cards = self.selected[0] if self.selected else []
    dragging_cards = self.dragging[0] if (self.dragging and self.has_dragged) else []

    t = self.ui.translator.get

    for i in range(4):
      x = 30 + i * 102
      card = self.freecells[i]
      if card and card not in dragging_cards:
        self.ui.draw_card(
            surface,
            card,
            x,
            22,
            is_hovered=card.rect.collidepoint(mouse_pos),
            is_selected=(card in selected_cards),
            is_hint=(card == hint_card),
        )
      else:
        self.ui.draw_empty_slot(surface, x, 22, t("free_slot"))

    for i, suit in enumerate(SUITS):
      x = 550 + i * 102
      pile = self.foundations[suit]
      is_f_hint = (
          hint_type == "foundation" and self.hint_data.get("suit") == suit
      )
      if pile:
        self.ui.draw_card(surface, pile[-1], x, 22, is_hint=is_f_hint)
      else:
        self.ui.draw_empty_slot(
            surface, x, 22, SUIT_SYMBOLS[suit], is_hint=is_f_hint
        )

    for col_idx, col in enumerate(self.columns):
      x = 45 + col_idx * 114
      visible = [c for c in col if c not in dragging_cards]
      is_col_hint = hint_type == "column" and self.hint_data.get("col") == col_idx
      if not visible:
        self.ui.draw_empty_slot(surface, x, 175, is_hint=is_col_hint)
      for r_idx, card in enumerate(visible):
        is_last = r_idx == len(visible) - 1
        self.ui.draw_card(
            surface,
            card,
            x,
            175 + r_idx * 27,
            is_hovered=card.rect.collidepoint(mouse_pos),
            is_selected=(card in selected_cards),
            is_hint=(card == hint_card) or (is_last and is_col_hint),
        )

    if self.dragging and self.has_dragged:
      moving_cards, _, _ = self.dragging
      dx = mouse_pos[0] - self.drag_offset[0]
      dy = mouse_pos[1] - self.drag_offset[1]
      for idx, card in enumerate(moving_cards):
        self.ui.draw_card(surface, card, dx, dy + idx * 27, is_dragging=True)

    pygame.draw.rect(surface, BG_DARK, (0, 666, 980, 54))
    pygame.draw.line(surface, (42, 110, 68), (0, 666), (980, 666), width=1)

    can_auto = self.can_auto_complete()
    self.btn_auto.enabled = can_auto
    self.btn_undo.enabled = len(self.history) > 0

    diff_lbl = self.settings.difficulty_short()
    time_str = self.ui.format_time(self.elapsed_seconds)
    info_center_x = 302 if can_auto else 360

    if self.hint_data:
      title = self.ui.font_sub.render(
          f"{self.hint_data['text']}  |  ⏱ {time_str}  |  ★ {self.score} p",
          True,
          HINT_HIGHLIGHT,
      )
    else:
      title = self.ui.font_sub.render(
          f"FREECELL ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  {t('moves')}: {self.moves}",
          True,
          (220, 240, 225),
      )
    surface.blit(title, title.get_rect(center=(info_center_x, 692)))

    self.btn_menu.draw(surface, self.ui.font_sub, mouse_pos)
    if can_auto:
      self.btn_auto.draw(surface, self.ui.font_sub, mouse_pos)
    self.btn_hint.draw(surface, self.ui.font_sub, mouse_pos)
    self.btn_undo.draw(surface, self.ui.font_sub, mouse_pos)
    self.btn_new.draw(surface, self.ui.font_sub, mouse_pos)

    if self.won or self.game_over:
      self.end_buttons = self.ui.draw_end_overlay(
          surface,
          self.won,
          self.moves,
          self.elapsed_seconds,
          self.score,
          self.settings.difficulty_label(),
          mouse_pos,
          can_undo=len(self.history) > 0,
      )