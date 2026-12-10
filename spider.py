import copy
import random
import time
import pygame
from ui import BG_COLOR, BG_DARK, CARD_H, CARD_W, HINT_HIGHLIGHT, RANKS, Button, Card


class SpiderGame:

  def __init__(self, renderer, settings, back_callback):
    self.ui = renderer
    self.settings = settings
    self.back_callback = back_callback
    t = self.ui.translator.get
    self.btn_menu = Button(14, 674, 108, 36, t("menu_btn"))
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
    """Generoi läpäistävän Spider-pakan, jossa avaus- ja jakokierrokset etenevät."""
    max_attempts = 80 if difficulty == "easy" else 40
    best_deck = None
    best_score = -1

    for _ in range(max_attempts):
      deck = [Card("♠", r, False) for _ in range(8) for r in RANKS]
      random.shuffle(deck)
      if self._simulate_solvable(deck, difficulty):
        return deck

      top_ranks = [deck[53 - i].rank for i in range(10)]
      sc = sum(
          1
          for i in range(10)
          for j in range(10)
          if abs(top_ranks[i] - top_ranks[j]) == 1
      )
      if sc > best_score:
        best_score = sc
        best_deck = deck

    return best_deck

  def _simulate_solvable(self, deck, difficulty):
    d = [Card(c.suit, c.rank, False) for c in deck]
    cols = [[] for _ in range(10)]
    for i in range(54):
      c = d.pop()
      if i >= 44:
        c.face_up = True
      cols[i % 10].append(c)

    stock = d
    completed = 0

    for _ in range(360):
      if completed == 8:
        return True

      for col in cols:
        if len(col) >= 13:
          tail = col[-13:]
          if all(c.face_up for c in tail) and [c.rank for c in tail] == list(
              range(13, 0, -1)
          ):
            del col[-13:]
            completed += 1
            if col and not col[-1].face_up:
              col[-1].face_up = True

      progressed = False
      for s_i, col in enumerate(cols):
        if not col:
          continue
        start = len(col) - 1
        while (
            start > 0
            and col[start - 1].face_up
            and col[start - 1].rank == col[start].rank + 1
        ):
          start -= 1
        top_card = col[start]

        for t_i, t_col in enumerate(cols):
          if s_i == t_i:
            continue
          if t_col and t_col[-1].rank == top_card.rank + 1:
            if start > 0 or len(t_col) > 0:
              t_col.extend(col[start:])
              del col[start:]
              if col and not col[-1].face_up:
                col[-1].face_up = True
              progressed = True
              break
        if progressed:
          break

      if progressed:
        continue

      empty_cols = [i for i, c in enumerate(cols) if not c]
      if empty_cols:
        for s_i, col in enumerate(cols):
          if len(col) > 1:
            start = len(col) - 1
            while (
                start > 0
                and col[start - 1].face_up
                and col[start - 1].rank == col[start].rank + 1
            ):
              start -= 1
            if start > 0 and not col[start - 1].face_up:
              t_i = empty_cols[0]
              cols[t_i].extend(col[start:])
              del col[start:]
              col[-1].face_up = True
              progressed = True
              break

      if progressed:
        continue

      if stock and all(len(c) > 0 for c in cols):
        for col in cols:
          c = stock.pop()
          c.face_up = True
          col.append(c)
      else:
        break

    threshold = 6 if difficulty == "easy" else 4
    return completed >= threshold

  def new_game(self):
    diff = self.settings.difficulty
    if diff in ("easy", "normal"):
      deck = self._generate_solvable_deck(diff)
    else:
      deck = [Card("♠", r, False) for _ in range(8) for r in RANKS]
      random.shuffle(deck)

    self.columns = [[] for _ in range(10)]
    for i in range(54):
      c = deck.pop()
      if i >= 44:
        c.face_up = True
      self.columns[i % 10].append(c)

    self.stock = deck
    self.completed_sets = 0
    self.score = 500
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
    self.selected = None  # (moving_cards, src_idx)
    self.warning_timer = 0
    self.hint_data = None

  def save_state(self):
    state = (
        copy.deepcopy(self.columns),
        copy.deepcopy(self.stock),
        self.completed_sets,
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
        self.stock,
        self.completed_sets,
        self.score,
        self.moves,
    ) = self.history.pop()
    self.btn_undo.enabled = len(self.history) > 0
    self.selected = None
    self.dragging = None
    self.hint_data = None
    self.won = False
    self.game_over = False
    self.ui.victory_cascade.stop()

  def check_win(self):
    if self.completed_sets == 8:
      self.won = True
      return True
    return False

  def is_game_over(self):
    if self.won:
      return False
    return self.find_available_move() is None

  def is_movable_stack(self, cards):
    for i in range(len(cards) - 1):
      if (
          not cards[i].face_up
          or not cards[i + 1].face_up
          or cards[i].rank != cards[i + 1].rank + 1
      ):
        return False
    return True

  def check_completed_suit(self, col_idx):
    col = self.columns[col_idx]
    if len(col) >= 13:
      last_13 = col[-13:]
      if all(c.face_up for c in last_13) and [c.rank for c in last_13] == list(
          range(13, 0, -1)
      ):
        del col[-13:]
        self.completed_sets += 1
        self.score += 100
        if col and not col[-1].face_up:
          col[-1].face_up = True
        self.check_win()

  def _execute_move(self, moving_cards, src_idx, t_col):
    if t_col == src_idx:
      return False
    col = self.columns[t_col]
    first_card = moving_cards[0]
    if not col or col[-1].rank == first_card.rank + 1:
      self.save_state()
      self.columns[t_col].extend(moving_cards)
      del self.columns[src_idx][-len(moving_cards) :]
      if self.columns[src_idx] and not self.columns[src_idx][-1].face_up:
        self.columns[src_idx][-1].face_up = True
      self.score = max(0, self.score - 1)
      self.moves += 1
      self.hint_data = None
      self.selected = None
      self.check_completed_suit(t_col)
      if not self.check_win():
        self.game_over = self.is_game_over()
      return True
    return False

  def find_available_move(self):
    t = self.ui.translator.get
    for src_idx, col in enumerate(self.columns):
      for idx in range(len(col)):
        stack = col[idx:]
        if self.is_movable_stack(stack):
          card = stack[0]
          is_full_seq_top = idx == 0 or not col[idx - 1].face_up
          if not is_full_seq_top:
            continue

          for dst_idx, dst_col in enumerate(self.columns):
            if src_idx == dst_idx:
              continue
            if dst_col and dst_col[-1].rank == card.rank + 1:
              return {
                  "card": card,
                  "type": "column",
                  "col": dst_idx,
                  "text": t("hint_column", card=card, col=dst_idx + 1),
              }

    if self.stock and all(len(c) > 0 for c in self.columns):
      return {
          "card": None,
          "type": "stock",
          "text": t("hint_deal_spider"),
      }

    for src_idx, col in enumerate(self.columns):
      if col:
        for dst_idx, dst_col in enumerate(self.columns):
          if not dst_col:
            return {
                "card": col[-1],
                "type": "column",
                "col": dst_idx,
                "text": t("hint_empty_col", card=col[-1]),
            }
    return None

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

    if event.type == pygame.MOUSEMOTION:
      if self.dragging and not self.has_dragged:
        dx = abs(event.pos[0] - self.drag_start_pos[0])
        dy = abs(event.pos[1] - self.drag_start_pos[1])
        if dx > 6 or dy > 6:
          self.has_dragged = True
      return

    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
      pos = event.pos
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

      stock_rect = pygame.Rect(830, 22, 115, CARD_H)
      if self.stock and stock_rect.collidepoint(pos):
        self.selected = None
        if any(len(c) == 0 for c in self.columns):
          self.warning_timer = 120
        else:
          self.save_state()
          self.hint_data = None
          for col_idx in range(10):
            c = self.stock.pop()
            c.face_up = True
            self.columns[col_idx].append(c)
            self.check_completed_suit(col_idx)
          self.moves += 1
          if not self.check_win():
            self.game_over = self.is_game_over()
        return

      # Jos korttipino on valittuna, kokeile siirtoa klikattuun kohdesarakkeeseen
      if self.selected:
        sel_cards, sel_idx = self.selected
        for t_col in range(10):
          col = self.columns[t_col]
          col_rect = (
              pygame.Rect(22 + t_col * 95, 175, 82, max(CARD_H, col[-1].rect.bottom - 175))
              if col
              else pygame.Rect(22 + t_col * 95, 175, 82, CARD_H)
          )
          if col_rect.collidepoint(pos):
            if t_col == sel_idx and sel_cards[0].rect.collidepoint(pos):
              self.selected = None
              return
            if self._execute_move(sel_cards, sel_idx, t_col):
              return

      # Valitse kortti tai pino sarakkeesta
      for col_idx, col in enumerate(self.columns):
        for card_idx in range(len(col) - 1, -1, -1):
          card = col[card_idx]
          if card.face_up and card.rect.collidepoint(pos):
            moving_cards = col[card_idx:]
            if self.is_movable_stack(moving_cards):
              self.dragging = (moving_cards, col_idx)
              self.drag_offset = (pos[0] - card.rect.x, pos[1] - card.rect.y)
              self.drag_start_pos = pos
              self.has_dragged = False
            return

      self.selected = None

    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
      if not self.dragging:
        return

      moving_cards, src_idx = self.dragging

      if not self.has_dragged:
        if self.selected and self.selected[0][0] == moving_cards[0]:
          self.selected = None
        else:
          self.selected = (moving_cards, src_idx)
        self.dragging = None
        return

      first_card = moving_cards[0]
      drop_center = first_card.rect.center

      for t_col in range(10):
        if t_col == src_idx:
          continue
        col = self.columns[t_col]
        target_rect = (
            col[-1].rect.inflate(15, 40)
            if col
            else pygame.Rect(22 + t_col * 95, 165, 82, CARD_H + 50)
        )
        if target_rect.collidepoint(drop_center):
          if self._execute_move(moving_cards, src_idx, t_col):
            break

      self.dragging = None
      self.has_dragged = False

  def draw(self, surface):
    if not self.won and not self.game_over:
      self.elapsed_seconds = time.time() - self.start_time

    surface.fill(BG_COLOR)
    mouse_pos = pygame.mouse.get_pos()

    t = self.ui.translator.get
    hint_card = self.hint_data["card"] if self.hint_data else None
    hint_type = self.hint_data["type"] if self.hint_data else None
    selected_cards = self.selected[0] if self.selected else []
    dragging_cards = self.dragging[0] if (self.dragging and self.has_dragged) else []

    deals = len(self.stock) // 10
    if deals > 0:
      for d in range(deals):
        self.ui.draw_card(
            surface,
            self.stock[-1],
            830 + d * 8,
            22,
            w=82,
            is_hint=(hint_type == "stock" and d == deals - 1),
        )
      lbl = self.ui.font_ui.render(
          t("deal_count", n=deals), True, (255, 255, 255)
      )
      surface.blit(lbl, (830, 150))
    else:
      self.ui.draw_empty_slot(surface, 830, 22, "0", w=82)

    for i in range(self.completed_sets):
      self.ui.draw_card(surface, Card("♠", 13, True), 30 + i * 28, 22, w=82)
    if self.completed_sets == 0:
      self.ui.draw_empty_slot(surface, 30, 22, t("empty_slot"), w=82)

    for col_idx, col in enumerate(self.columns):
      x = 22 + col_idx * 95
      visible = [c for c in col if c not in dragging_cards]
      is_col_hint = hint_type == "column" and self.hint_data.get("col") == col_idx
      if not visible:
        self.ui.draw_empty_slot(surface, x, 175, w=82, is_hint=is_col_hint)
      y = 175
      for r_idx, card in enumerate(visible):
        is_last = r_idx == len(visible) - 1
        self.ui.draw_card(
            surface,
            card,
            x,
            y,
            w=82,
            is_hovered=card.face_up and card.rect.collidepoint(mouse_pos),
            is_selected=(card in selected_cards),
            is_hint=(card == hint_card) or (is_last and is_col_hint),
        )
        y += 23 if card.face_up else 11

    if self.dragging and self.has_dragged:
      moving_cards, _ = self.dragging
      dx = mouse_pos[0] - self.drag_offset[0]
      dy = mouse_pos[1] - self.drag_offset[1]
      for idx, card in enumerate(moving_cards):
        self.ui.draw_card(
            surface, card, dx, dy + idx * 23, w=82, is_dragging=True
        )

    if self.warning_timer > 0:
      self.warning_timer -= 1
      warn = self.ui.font_ui.render(
          t("spider_empty_warn"), True, (255, 100, 100)
      )
      surface.blit(warn, warn.get_rect(center=(490, 90)))

    pygame.draw.rect(surface, BG_DARK, (0, 666, 980, 54))
    pygame.draw.line(surface, (42, 110, 68), (0, 666), (980, 666), width=1)

    self.btn_undo.enabled = len(self.history) > 0
    diff_lbl = self.settings.difficulty_short()
    time_str = self.ui.format_time(self.elapsed_seconds)
    if self.hint_data:
      title = self.ui.font_sub.render(
          f"{self.hint_data['text']}  |  ⏱ {time_str}  |  ★ {self.score} p",
          True,
          HINT_HIGHLIGHT,
      )
    else:
      title = self.ui.font_sub.render(
          f"SPIDER ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  {t('moves')}: {self.moves}",
          True,
          (220, 240, 225),
      )
    surface.blit(title, title.get_rect(center=(360, 692)))

    self.btn_menu.draw(surface, self.ui.font_sub, mouse_pos)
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