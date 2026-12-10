import copy
import random
import time
import pygame
from ui import BG_COLOR, BG_DARK, HINT_HIGHLIGHT, RANKS, SUITS, Button, Card


class TriPeaksGame:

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
    self.card_w = 72
    self.card_h = 104
    self.end_buttons = (None, None, None)
    self.new_game()

  def _generate_solvable_deck(self, difficulty):
    """Generoi läpäistävän TriPeaks-pakan, joka ratkeaa nostopakalla."""
    max_attempts = 160 if difficulty == "easy" else 80
    best_deck = None
    best_cleared = -1

    for _ in range(max_attempts):
      deck = [Card(s, r, False) for s in SUITS for r in RANKS]
      random.shuffle(deck)
      cleared = self._simulate_cleared(deck)
      if cleared == 28:
        return deck
      if cleared > best_cleared:
        best_cleared = cleared
        best_deck = deck

    return best_deck

  def _simulate_cleared(self, deck):
    d = [Card(c.suit, c.rank, False) for c in deck]
    board = [None] * 28
    for i in range(28):
      c = d.pop()
      if i >= 18:
        c.face_up = True
      board[i] = c

    waste_top = d.pop()
    stock = d

    def blockers(idx):
      if idx < 3:
        return (idx * 2 + 3, idx * 2 + 4)
      if idx < 9:
        offset = idx - 3
        return (9 + offset + offset // 2, 10 + offset + offset // 2)
      if idx < 18:
        return (idx + 9, idx + 10)
      return ()

    def free(idx):
      if board[idx] is None:
        return False
      return all(board[b] is None for b in blockers(idx))

    while True:
      # Etsi pelattavat kortit ja suosi niitä jotka vapauttavat eniten uusia
      playable = [
          i
          for i in range(28)
          if free(i) and self.is_adjacent_rank(board[i], waste_top)
      ]
      if playable:
        chosen = min(playable)
        waste_top = board[chosen]
        board[chosen] = None
        continue
      elif stock:
        waste_top = stock.pop()
        continue
      else:
        break

    return sum(1 for c in board if c is None)

  def new_game(self):
    diff = self.settings.difficulty
    if diff in ("easy", "normal"):
      deck = self._generate_solvable_deck(diff)
    else:
      deck = [Card(s, r, False) for s in SUITS for r in RANKS]
      random.shuffle(deck)

    self.board = [None] * 28
    self.positions = []

    for p in range(3):
      self.positions.append((190 + p * 264, 70))

    for p in range(3):
      base_x = 146 + p * 264
      self.positions.append((base_x, 140))
      self.positions.append((base_x + 88, 140))

    for c in range(9):
      self.positions.append((102 + c * 88, 210))

    for c in range(10):
      self.positions.append((58 + c * 88, 280))

    for i in range(28):
      c = deck.pop()
      if i >= 18:
        c.face_up = True
      self.board[i] = c

    first_waste = deck.pop()
    first_waste.face_up = True
    self.waste = [first_waste]
    self.stock = deck
    self.score = 0
    self.moves = 0
    self.streak = 0
    self.won = False
    self.game_over = False
    self.start_time = time.time()
    self.elapsed_seconds = 0
    self.ui.victory_cascade.stop()

    self.history = []
    self.btn_undo.enabled = False
    self.hint_data = None

  def save_state(self):
    state = (
        copy.deepcopy(self.board),
        copy.deepcopy(self.stock),
        copy.deepcopy(self.waste),
        self.score,
        self.moves,
        self.streak,
    )
    self.history.append(state)
    self.btn_undo.enabled = True

  def undo(self):
    if not self.history:
      return
    (
        self.board,
        self.stock,
        self.waste,
        self.score,
        self.moves,
        self.streak,
    ) = self.history.pop()
    self.btn_undo.enabled = len(self.history) > 0
    self.hint_data = None
    self.won = False
    self.game_over = False
    self.ui.victory_cascade.stop()

  def get_blocking_indices(self, idx):
    if idx < 3:
      return (idx * 2 + 3, idx * 2 + 4)
    if idx < 9:
      offset = idx - 3
      return (9 + offset + offset // 2, 10 + offset + offset // 2)
    if idx < 18:
      return (idx + 9, idx + 10)
    return ()

  def is_card_free(self, idx):
    if self.board[idx] is None:
      return False
    b1, b2 = self.get_blocking_indices(idx)
    return self.board[b1] is None and self.board[b2] is None

  def update_face_up_cards(self):
    for i in range(28):
      if self.board[i] is not None and self.is_card_free(i):
        self.board[i].face_up = True

  def is_adjacent_rank(self, card1, card2):
    diff = abs(card1.rank - card2.rank)
    return diff == 1 or diff == 12

  def check_win(self):
    if all(c is None for c in self.board):
      self.won = True
      return True
    return False

  def is_game_over(self):
    if self.won:
      return False
    return self.find_available_move() is None

  def find_available_move(self):
    t = self.ui.translator.get
    top_waste = self.waste[-1]
    for i in range(27, -1, -1):
      card = self.board[i]
      if card is not None and self.is_card_free(i):
        if self.is_adjacent_rank(card, top_waste):
          return {
              "card": card,
              "type": "board",
              "text": t("hint_play_card", card=card),
          }

    if self.stock:
      return {
          "card": None,
          "type": "stock",
          "text": t("hint_draw_stock"),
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

      stock_rect = pygame.Rect(370, 480, self.card_w, self.card_h)
      if self.stock and stock_rect.collidepoint(pos):
        self.save_state()
        c = self.stock.pop()
        c.face_up = True
        self.waste.append(c)
        self.streak = 0
        self.moves += 1
        self.hint_data = None
        if not self.check_win():
          self.game_over = self.is_game_over()
        return

      top_waste = self.waste[-1]
      for i in range(27, -1, -1):
        card = self.board[i]
        if card is not None and self.is_card_free(i):
          if card.rect.collidepoint(pos) and self.is_adjacent_rank(
              card, top_waste
          ):
            self.save_state()
            self.waste.append(card)
            self.board[i] = None
            self.streak += 1
            self.score += 15 * self.streak
            self.moves += 1
            self.hint_data = None
            self.update_face_up_cards()
            if not self.check_win():
              self.game_over = self.is_game_over()
            return

  def draw(self, surface):
    if not self.won and not self.game_over:
      self.elapsed_seconds = time.time() - self.start_time

    surface.fill(BG_COLOR)
    mouse_pos = pygame.mouse.get_pos()

    t = self.ui.translator.get
    hint_card = self.hint_data["card"] if self.hint_data else None
    hint_type = self.hint_data["type"] if self.hint_data else None

    for i in range(28):
      card = self.board[i]
      if card is not None:
        x, y = self.positions[i]
        is_free = self.is_card_free(i)
        self.ui.draw_card(
            surface,
            card,
            x,
            y,
            w=self.card_w,
            h=self.card_h,
            is_hovered=is_free and card.rect.collidepoint(mouse_pos),
            is_hint=(card == hint_card),
        )

    if self.stock:
      self.ui.draw_card(
          surface,
          self.stock[-1],
          370,
          480,
          w=self.card_w,
          h=self.card_h,
          is_hint=(hint_type == "stock"),
      )
      cnt = self.ui.font_sub.render(
          f"{len(self.stock)}", True, (255, 255, 255)
      )
      surface.blit(cnt, (396, 592))
    else:
      self.ui.draw_empty_slot(
          surface, 370, 480, t("empty_slot"), w=self.card_w, h=self.card_h
      )

    if self.waste:
      self.ui.draw_card(
          surface, self.waste[-1], 490, 480, w=self.card_w, h=self.card_h
      )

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
          f"TRIPEAKS ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  {t('streak')}: {self.streak}",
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