import copy
import random
import time
import pygame
from ui import BG_COLOR, BG_DARK, HINT_HIGHLIGHT, RANKS, SUITS, Button, Card


class PyramidGame:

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
    """Generoi pakan, jolla pyramidin läpäisy (summa 13) on varmistettu."""
    max_attempts = 200 if difficulty == "easy" else 100
    best_deck = None
    best_remaining = 29

    for _ in range(max_attempts):
      deck = [Card(s, r, True) for s in SUITS for r in RANKS]
      random.shuffle(deck)
      rem = self._simulate_remaining(deck)
      if rem == 0:
        return deck
      if rem < best_remaining:
        best_remaining = rem
        best_deck = deck

    return best_deck

  def _simulate_remaining(self, deck):
    d = [Card(c.suit, c.rank, True) for c in deck]
    pyr = []
    for r in range(7):
      pyr.append([d.pop() for _ in range(r + 1)])
    stock = d
    waste = []
    recycles = 0

    def is_free(r, c):
      if pyr[r][c] is None:
        return False
      if r == 6:
        return True
      return pyr[r + 1][c] is None and pyr[r + 1][c + 1] is None

    while True:
      if all(card is None for row in pyr for card in row):
        return 0

      free_pyr = [
          (r, c, pyr[r][c]) for r in range(7) for c in range(r + 1) if is_free(r, c)
      ]

      # 1. Poista kuninkaat (13)
      king_p = next((x for x in free_pyr if x[2].rank == 13), None)
      if king_p:
        pyr[king_p[0]][king_p[1]] = None
        continue

      if waste and waste[-1].rank == 13:
        waste.pop()
        continue

      # 2. Pariuta pyramidin sisällä (poistaa kaksi korttia kerralla)
      paired = False
      for i in range(len(free_pyr)):
        for j in range(i + 1, len(free_pyr)):
          if free_pyr[i][2].rank + free_pyr[j][2].rank == 13:
            pyr[free_pyr[i][0]][free_pyr[i][1]] = None
            pyr[free_pyr[j][0]][free_pyr[j][1]] = None
            paired = True
            break
        if paired:
          break
      if paired:
        continue

      # 3. Pariuta nostopakan kanssa
      if waste:
        top = waste[-1]
        match_p = next((x for x in free_pyr if x[2].rank + top.rank == 13), None)
        if match_p:
          pyr[match_p[0]][match_p[1]] = None
          waste.pop()
          continue

      # 4. Käännä pakasta
      if stock:
        waste.append(stock.pop())
      elif waste and recycles < 2:
        recycles += 1
        while waste:
          stock.append(waste.pop())
      else:
        break

    return sum(1 for row in pyr for c in row if c is not None)

  def new_game(self):
    diff = self.settings.difficulty
    if diff in ("easy", "normal"):
      deck = self._generate_solvable_deck(diff)
    else:
      deck = [Card(s, r, True) for s in SUITS for r in RANKS]
      random.shuffle(deck)

    self.pyramid = []
    for r in range(7):
      row = []
      for c in range(r + 1):
        row.append(deck.pop())
      self.pyramid.append(row)

    self.stock = deck
    self.waste = []
    self.recycles_left = 2
    self.selected = None
    self.score = 0
    self.moves = 0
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
        copy.deepcopy(self.pyramid),
        copy.deepcopy(self.stock),
        copy.deepcopy(self.waste),
        self.recycles_left,
        self.score,
        self.moves,
    )
    self.history.append(state)
    self.btn_undo.enabled = True

  def undo(self):
    if not self.history:
      return
    (
        self.pyramid,
        self.stock,
        self.waste,
        self.recycles_left,
        self.score,
        self.moves,
    ) = self.history.pop()
    self.btn_undo.enabled = len(self.history) > 0
    self.selected = None
    self.hint_data = None
    self.won = False
    self.game_over = False
    self.ui.victory_cascade.stop()

  def is_card_free(self, r, c):
    if self.pyramid[r][c] is None:
      return False
    if r == 6:
      return True
    return (
        self.pyramid[r + 1][c] is None and self.pyramid[r + 1][c + 1] is None
    )

  def check_win(self):
    if all(card is None for row in self.pyramid for card in row):
      self.won = True
      return True
    return False

  def is_game_over(self):
    if self.won:
      return False
    return self.find_available_move() is None

  def find_available_move(self):
    t = self.ui.translator.get
    playable = []
    for r in range(7):
      for c in range(r + 1):
        if self.is_card_free(r, c):
          playable.append(self.pyramid[r][c])
    if self.waste:
      playable.append(self.waste[-1])

    for card in playable:
      if card.rank == 13:
        return {
            "cards": [card],
            "type": "pair",
            "text": t("hint_remove_king", card=card),
        }

    for i in range(len(playable)):
      for j in range(i + 1, len(playable)):
        if playable[i].rank + playable[j].rank == 13:
          return {
              "cards": [playable[i], playable[j]],
              "type": "pair",
              "text": t("hint_pair_13", c1=playable[i], c2=playable[j]),
          }

    if self.stock or (self.waste and self.recycles_left > 0):
      return {
          "cards": [],
          "type": "stock",
          "text": t("hint_turn_stock"),
      }

    return None

  def remove_selection(self, sel):
    src, r, c = sel
    if src == "pyramid":
      self.pyramid[r][c] = None
    elif src == "waste":
      self.waste.pop()

  def get_selected_card(self):
    if not self.selected:
      return None
    src, r, c = self.selected
    if src == "pyramid":
      return self.pyramid[r][c]
    elif src == "waste" and self.waste:
      return self.waste[-1]
    return None

  def handle_click_on_target(self, target_src, r, c, card):
    if card.rank == 13:
      self.save_state()
      self.remove_selection((target_src, r, c))
      self.selected = None
      self.hint_data = None
      self.score += 20
      self.moves += 1
      if not self.check_win():
        self.game_over = self.is_game_over()
      return

    if not self.selected:
      self.selected = (target_src, r, c)
      return

    if self.selected == (target_src, r, c):
      self.selected = None
      return

    sel_card = self.get_selected_card()
    if sel_card and sel_card.rank + card.rank == 13:
      self.save_state()
      if self.selected[0] == "waste" and target_src == "waste":
        self.selected = None
        return
      self.remove_selection(self.selected)
      self.remove_selection((target_src, r, c))
      self.selected = None
      self.hint_data = None
      self.score += 30
      self.moves += 1
      if not self.check_win():
        self.game_over = self.is_game_over()
    else:
      self.selected = (target_src, r, c)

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

      stock_rect = pygame.Rect(40, 495, self.card_w, self.card_h)
      if stock_rect.collidepoint(pos):
        self.selected = None
        self.hint_data = None
        if self.stock:
          self.save_state()
          c = self.stock.pop()
          c.face_up = True
          self.waste.append(c)
          self.moves += 1
          if not self.check_win():
            self.game_over = self.is_game_over()
        elif self.waste and self.recycles_left > 0:
          self.save_state()
          self.recycles_left -= 1
          while self.waste:
            self.stock.append(self.waste.pop())
          self.moves += 1
          if not self.check_win():
            self.game_over = self.is_game_over()
        return

      if self.waste:
        top_w = self.waste[-1]
        if top_w.rect.collidepoint(pos):
          self.handle_click_on_target("waste", 0, 0, top_w)
          return

      for r in range(6, -1, -1):
        for c in range(r + 1):
          card = self.pyramid[r][c]
          if card is not None and self.is_card_free(r, c):
            if card.rect.collidepoint(pos):
              self.handle_click_on_target("pyramid", r, c, card)
              return

  def draw(self, surface):
    if not self.won and not self.game_over:
      self.elapsed_seconds = time.time() - self.start_time

    surface.fill(BG_COLOR)
    mouse_pos = pygame.mouse.get_pos()

    t = self.ui.translator.get
    sel_card = self.get_selected_card()
    hint_cards = self.hint_data["cards"] if self.hint_data else []
    hint_type = self.hint_data["type"] if self.hint_data else None

    for r in range(7):
      row_width = r * 84 + self.card_w
      start_x = (980 - row_width) // 2
      y = 32 + r * 58
      for c in range(r + 1):
        card = self.pyramid[r][c]
        if card is not None:
          x = start_x + c * 84
          is_free = self.is_card_free(r, c)
          self.ui.draw_card(
              surface,
              card,
              x,
              y,
              w=self.card_w,
              h=self.card_h,
              is_hovered=is_free and card.rect.collidepoint(mouse_pos),
              is_selected=(card == sel_card),
              is_hint=(card in hint_cards),
          )

    if self.stock:
      self.ui.draw_card(
          surface,
          self.stock[-1],
          40,
          495,
          w=self.card_w,
          h=self.card_h,
          is_hint=(hint_type == "stock"),
      )
    else:
      lbl = f"↻ {self.recycles_left}" if self.recycles_left > 0 else t("empty_slot")
      self.ui.draw_empty_slot(
          surface,
          40,
          495,
          lbl,
          w=self.card_w,
          h=self.card_h,
          is_hint=(hint_type == "stock"),
      )

    if self.waste:
      top_w = self.waste[-1]
      self.ui.draw_card(
          surface,
          top_w,
          135,
          495,
          w=self.card_w,
          h=self.card_h,
          is_hovered=top_w.rect.collidepoint(mouse_pos),
          is_selected=(top_w == sel_card),
          is_hint=(top_w in hint_cards),
      )
    else:
      self.ui.draw_empty_slot(surface, 135, 495, w=self.card_w, h=self.card_h)

    cnt = self.ui.font_sub.render(
        t("stock_count", n=len(self.stock)), True, (180, 225, 190)
    )
    surface.blit(cnt, (40, 610))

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
          f"PYRAMID ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  {t('moves')}: {self.moves}",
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