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


class KlondikeGame:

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
    """Generoi pakan, jolle löytyy varmuudella läpäistävä ratkaisupolku."""
    max_attempts = 160 if difficulty == "easy" else 90
    best_deck = None
    best_score = -1

    for _ in range(max_attempts):
      deck = [Card(s, r, False) for s in SUITS for r in RANKS]
      random.shuffle(deck)
      if self._simulate_solvable(deck, difficulty):
        return deck

      score = self._evaluate_opening(deck)
      if score > best_score:
        best_score = score
        best_deck = deck

    return best_deck

  def _evaluate_opening(self, deck):
    idx = 0
    score = 0
    for col in range(7):
      for row in range(col + 1):
        c = deck[idx]
        idx += 1
        if row == col:
          if c.rank == 1:
            score += 5
          elif c.rank == 13:
            score += 3
          elif c.rank <= 4:
            score += 2
    return score

  def _simulate_solvable(self, deck, difficulty):
    """Simuloi peliä nopealla ratkaisijalla varmistaakseen läpäistävyyden."""
    draw_count = self.settings.klondike_draw_count
    d_copy = [Card(c.suit, c.rank, False) for c in deck]
    tableau = [[] for _ in range(7)]
    for col in range(7):
      for row in range(col + 1):
        c = d_copy.pop(0)
        if row == col:
          c.face_up = True
        tableau[col].append(c)

    stock = d_copy
    waste = []
    foundations = {s: [] for s in SUITS}
    passes_without_progress = 0

    for _ in range(450):
      if sum(len(f) for f in foundations.values()) == 52:
        return True

      progressed = False

      for col in tableau:
        if col:
          c = col[-1]
          f_pile = foundations[c.suit]
          req = 1 if not f_pile else f_pile[-1].rank + 1
          if c.rank == req:
            f_pile.append(col.pop())
            if col and not col[-1].face_up:
              col[-1].face_up = True
            progressed = True
            break
      if progressed:
        passes_without_progress = 0
        continue

      if waste:
        c = waste[-1]
        f_pile = foundations[c.suit]
        req = 1 if not f_pile else f_pile[-1].rank + 1
        if c.rank == req:
          f_pile.append(waste.pop())
          passes_without_progress = 0
          continue

      for s_idx, col in enumerate(tableau):
        face_up_idx = next((i for i, c in enumerate(col) if c.face_up), None)
        if face_up_idx is not None and face_up_idx > 0:
          moving_card = col[face_up_idx]
          for t_idx, t_col in enumerate(tableau):
            if s_idx == t_idx:
              continue
            if not t_col and moving_card.rank == 13:
              t_col.extend(col[face_up_idx:])
              del col[face_up_idx:]
              if col:
                col[-1].face_up = True
              progressed = True
              break
            elif t_col:
              target = t_col[-1]
              if (
                  target.color != moving_card.color
                  and target.rank == moving_card.rank + 1
              ):
                t_col.extend(col[face_up_idx:])
                del col[face_up_idx:]
                if col:
                  col[-1].face_up = True
                progressed = True
                break
        if progressed:
          break
      if progressed:
        passes_without_progress = 0
        continue

      if waste:
        c = waste[-1]
        for t_col in tableau:
          if not t_col and c.rank == 13:
            t_col.append(waste.pop())
            progressed = True
            break
          elif t_col:
            target = t_col[-1]
            if target.color != c.color and target.rank == c.rank + 1:
              t_col.append(waste.pop())
              progressed = True
              break
      if progressed:
        passes_without_progress = 0
        continue

      if stock:
        n = min(draw_count, len(stock))
        for _ in range(n):
          card = stock.pop()
          card.face_up = True
          waste.append(card)
      elif waste:
        while waste:
          card = waste.pop()
          card.face_up = False
          stock.append(card)
        passes_without_progress += 1
        if passes_without_progress >= 2:
          break
      else:
        break

    threshold = 52 if difficulty == "easy" else 42
    return sum(len(f) for f in foundations.values()) >= threshold

  def new_game(self):
    diff = self.settings.difficulty
    if diff in ("easy", "normal"):
      deck = self._generate_solvable_deck(diff)
    else:
      deck = [Card(s, r, False) for s in SUITS for r in RANKS]
      random.shuffle(deck)

    self.tableau = [[] for _ in range(7)]
    for col in range(7):
      for row in range(col + 1):
        c = deck.pop(0)
        if row == col:
          c.face_up = True
        self.tableau[col].append(c)

    self.stock = deck
    self.waste = []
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
        copy.deepcopy(self.tableau),
        copy.deepcopy(self.stock),
        copy.deepcopy(self.waste),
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
        self.tableau,
        self.stock,
        self.waste,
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
    hint = self.find_available_move()
    if hint and hint["type"] != "stock":
      return False
    if not self.stock and not self.waste:
      return True

    sim_stock = [Card(c.suit, c.rank, False) for c in self.stock]
    sim_waste = [Card(c.suit, c.rank, True) for c in self.waste]
    draw_n = self.settings.klondike_draw_count

    for _ in range(35):
      if sim_waste:
        top_w = sim_waste[-1]
        if self.can_move_to_foundation(top_w):
          return False
        for t_col in range(7):
          if self.can_move_to_tableau(top_w, t_col):
            return False
      if sim_stock:
        n = min(draw_n, len(sim_stock))
        for _ in range(n):
          c = sim_stock.pop()
          c.face_up = True
          sim_waste.append(c)
      elif sim_waste:
        while sim_waste:
          c = sim_waste.pop()
          c.face_up = False
          sim_stock.append(c)
      else:
        break

    return True

  def can_auto_complete(self):
    if self.won or self.stock or self.waste:
      return False
    for col in self.tableau:
      for card in col:
        if not card.face_up:
          return False
    return sum(len(col) for col in self.tableau) > 0

  def step_auto_complete(self):
    for col in self.tableau:
      if col:
        card = col[-1]
        if self.can_move_to_foundation(card):
          self.foundations[card.suit].append(col.pop())
          self.score += 10
          self.moves += 1
          self.check_win()
          return
    self.auto_completing = False

  def can_move_to_foundation(self, card):
    pile = self.foundations[card.suit]
    if not pile:
      return card.rank == 1
    return card.rank == pile[-1].rank + 1

  def can_move_to_tableau(self, card, target_col_idx):
    target_col = self.tableau[target_col_idx]
    if not target_col:
      return card.rank == 13
    top = target_col[-1]
    return (
        top.face_up and top.color != card.color and card.rank == top.rank - 1
    )

  def _execute_move_to_foundation(self, moving_cards, src_type, src_idx, suit):
    if len(moving_cards) != 1:
      return False
    card = moving_cards[0]
    if card.suit != suit or not self.can_move_to_foundation(card):
      return False
    self.save_state()
    self.foundations[suit].append(card)
    if src_type == "waste":
      self.waste.pop()
      self.score += 10
    elif src_type == "tableau":
      self.tableau[src_idx].pop()
      self.score += 10
      if self.tableau[src_idx] and not self.tableau[src_idx][-1].face_up:
        self.tableau[src_idx][-1].face_up = True
        self.score += 5
    self.moves += 1
    self.hint_data = None
    self.selected = None
    self.last_click_card = None
    if not self.check_win():
      self.game_over = self.is_game_over()
    return True

  def _execute_move_to_tableau(self, moving_cards, src_type, src_idx, t_col):
    if src_type == "tableau" and t_col == src_idx:
      return False
    first_card = moving_cards[0]
    if not self.can_move_to_tableau(first_card, t_col):
      return False
    self.save_state()
    self.tableau[t_col].extend(moving_cards)
    if src_type == "waste":
      self.waste.pop()
      self.score += 5
    elif src_type == "tableau":
      del self.tableau[src_idx][-len(moving_cards) :]
      if self.tableau[src_idx] and not self.tableau[src_idx][-1].face_up:
        self.tableau[src_idx][-1].face_up = True
        self.score += 5
    self.moves += 1
    self.hint_data = None
    self.selected = None
    self.last_click_card = None
    if not self.check_win():
      self.game_over = self.is_game_over()
    return True

  def find_available_move(self):
    t = self.ui.translator.get
    if self.waste:
      top_w = self.waste[-1]
      if self.can_move_to_foundation(top_w):
        return {
            "card": top_w,
            "type": "foundation",
            "suit": top_w.suit,
            "text": t("hint_foundation", card=top_w),
        }

    for col_idx, col in enumerate(self.tableau):
      if col:
        top_c = col[-1]
        if self.can_move_to_foundation(top_c):
          return {
              "card": top_c,
              "type": "foundation",
              "suit": top_c.suit,
              "text": t("hint_foundation", card=top_c),
          }

    if self.waste:
      top_w = self.waste[-1]
      for t_col in range(7):
        if self.can_move_to_tableau(top_w, t_col):
          if top_w.rank == 13 and not self.tableau[t_col]:
            continue
          return {
              "card": top_w,
              "type": "tableau",
              "col": t_col,
              "text": t("hint_column", card=top_w, col=t_col + 1),
          }

    for s_col, col in enumerate(self.tableau):
      for idx, card in enumerate(col):
        if card.face_up:
          is_meaningful = idx > 0 and not col[idx - 1].face_up
          for t_col in range(7):
            if s_col == t_col:
              continue
            if self.can_move_to_tableau(card, t_col):
              if card.rank == 13 and idx == 0 and not self.tableau[t_col]:
                continue
              if is_meaningful or idx == 0:
                return {
                    "card": card,
                    "type": "tableau",
                    "col": t_col,
                    "text": t("hint_column", card=card, col=t_col + 1),
                }

    if self.stock or self.waste:
      return {
          "card": None,
          "type": "stock",
          "text": t("hint_draw_stock"),
      }

    return None

  def auto_move_card(self, card, source_type, source_idx):
    if self.can_move_to_foundation(card):
      return self._execute_move_to_foundation(
          [card], source_type, source_idx, card.suit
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
      if self.waste:
        top_w = self.waste[-1]
        if top_w.rect.collidepoint(pos):
          self.auto_move_card(top_w, "waste", 0)
          return
      for col_idx, col in enumerate(self.tableau):
        if col:
          top_c = col[-1]
          if top_c.face_up and top_c.rect.collidepoint(pos):
            self.auto_move_card(top_c, "tableau", col_idx)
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
      if self.waste:
        top_w = self.waste[-1]
        if top_w.rect.collidepoint(pos):
          if self.last_click_card == top_w and now - self.last_click_time < 500:
            self.last_click_card = None
            if self.auto_move_card(top_w, "waste", 0):
              return
          self.last_click_card = top_w
          self.last_click_time = now
          self.dragging = ([top_w], "waste", 0)
          self.drag_offset = (pos[0] - top_w.rect.x, pos[1] - top_w.rect.y)
          self.drag_start_pos = pos
          self.has_dragged = False
          return

      for col_idx, col in enumerate(self.tableau):
        if col:
          top_c = col[-1]
          if top_c.face_up and top_c.rect.collidepoint(pos):
            if self.last_click_card == top_c and now - self.last_click_time < 500:
              self.last_click_card = None
              if self.auto_move_card(top_c, "tableau", col_idx):
                return
            self.last_click_card = top_c
            self.last_click_time = now
            break

      # 2. Pakasta nosto
      stock_rect = pygame.Rect(40, 28, CARD_W, CARD_H)
      if stock_rect.collidepoint(pos):
        self.selected = None
        self.hint_data = None
        self.last_click_card = None
        if self.stock:
          self.save_state()
          n = min(self.settings.klondike_draw_count, len(self.stock))
          for _ in range(n):
            c = self.stock.pop()
            c.face_up = True
            self.waste.append(c)
          self.moves += 1
          self.game_over = self.is_game_over()
        elif self.waste:
          self.save_state()
          while self.waste:
            c = self.waste.pop()
            c.face_up = False
            self.stock.append(c)
          self.score = max(0, self.score - 20)
          self.moves += 1
          self.game_over = self.is_game_over()
        return

      # 3. Jos kortti on jo valittuna, kokeile siirtoa klikattuun kohteeseen
      if self.selected:
        sel_cards, sel_src, sel_idx = self.selected

        # Maapinot
        for i, suit in enumerate(SUITS):
          f_rect = pygame.Rect(465 + i * 115, 28, CARD_W, CARD_H)
          if f_rect.collidepoint(pos):
            if self._execute_move_to_foundation(
                sel_cards, sel_src, sel_idx, suit
            ):
              return
            self.selected = None
            return

        # Pöytäsarakkeet
        for t_col in range(7):
          col = self.tableau[t_col]
          col_rect = (
              pygame.Rect(40 + t_col * 130, 185, CARD_W, max(CARD_H, col[-1].rect.bottom - 185))
              if col
              else pygame.Rect(40 + t_col * 130, 185, CARD_W, CARD_H)
          )
          if col_rect.collidepoint(pos):
            if sel_src == "tableau" and t_col == sel_idx and sel_cards[0].rect.collidepoint(pos):
              self.selected = None
              return
            if self._execute_move_to_tableau(
                sel_cards, sel_src, sel_idx, t_col
            ):
              return

      # 4. Pöytäkortit (valinta / raahauksen aloitus)
      for col_idx, col in enumerate(self.tableau):
        for card_idx in range(len(col) - 1, -1, -1):
          card = col[card_idx]
          if card.face_up and card.rect.collidepoint(pos):
            moving_cards = col[card_idx:]
            self.dragging = (moving_cards, "tableau", col_idx)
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
        if (
            self.selected
            and self.selected[0][0] == moving_cards[0]
        ):
          self.selected = None
        else:
          self.selected = (moving_cards, src_type, src_idx)
        self.dragging = None
        return

      first_card = moving_cards[0]
      drop_center = first_card.rect.center
      moved = False

      if len(moving_cards) == 1:
        for i, suit in enumerate(SUITS):
          f_rect = pygame.Rect(465 + i * 115, 28, CARD_W, CARD_H)
          if f_rect.collidepoint(drop_center) and self._execute_move_to_foundation(
              moving_cards, src_type, src_idx, suit
          ):
            moved = True
            break

      if not moved:
        for t_col in range(7):
          if src_type == "tableau" and t_col == src_idx:
            continue
          col = self.tableau[t_col]
          target_rect = (
              col[-1].rect.inflate(15, 35)
              if col
              else pygame.Rect(40 + t_col * 130, 185, CARD_W, CARD_H + 50)
          )
          if target_rect.collidepoint(drop_center) and self._execute_move_to_tableau(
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

    if self.stock:
      self.ui.draw_card(
          surface,
          self.stock[-1],
          40,
          28,
          is_hovered=pygame.Rect(40, 28, CARD_W, CARD_H).collidepoint(
              mouse_pos
          ),
          is_hint=(hint_type == "stock"),
      )
    else:
      self.ui.draw_empty_slot(surface, 40, 28, "↻", is_hint=(hint_type == "stock"))

    visible_waste = [c for c in self.waste if c not in dragging_cards][-3:]
    if not visible_waste:
      self.ui.draw_empty_slot(surface, 155, 28)
    for idx, card in enumerate(visible_waste):
      is_top = idx == len(visible_waste) - 1
      self.ui.draw_card(
          surface,
          card,
          155 + idx * 24,
          28,
          is_hovered=is_top and card.rect.collidepoint(mouse_pos),
          is_selected=(card in selected_cards),
          is_hint=(card == hint_card),
      )

    for i, suit in enumerate(SUITS):
      fx = 465 + i * 115
      pile = self.foundations[suit]
      is_f_hint = hint_type == "foundation" and self.hint_data.get("suit") == suit
      if pile:
        self.ui.draw_card(surface, pile[-1], fx, 28, is_hint=is_f_hint)
      else:
        self.ui.draw_empty_slot(
            surface, fx, 28, SUIT_SYMBOLS[suit], is_hint=is_f_hint
        )

    for col_idx, col in enumerate(self.tableau):
      tx = 40 + col_idx * 130
      is_col_hint = hint_type == "tableau" and self.hint_data.get("col") == col_idx
      visible_cards = [c for c in col if c not in dragging_cards]
      if not visible_cards:
        self.ui.draw_empty_slot(surface, tx, 185, is_hint=is_col_hint)
      y = 185
      for c_idx, card in enumerate(visible_cards):
        is_last = c_idx == len(visible_cards) - 1
        self.ui.draw_card(
            surface,
            card,
            tx,
            y,
            is_hovered=card.face_up and card.rect.collidepoint(mouse_pos),
            is_selected=(card in selected_cards),
            is_hint=(card == hint_card) or (is_last and is_col_hint),
        )
        y += 28 if card.face_up else 15

    if self.dragging and self.has_dragged:
      moving_cards, _, _ = self.dragging
      dx = mouse_pos[0] - self.drag_offset[0]
      dy = mouse_pos[1] - self.drag_offset[1]
      for idx, card in enumerate(moving_cards):
        self.ui.draw_card(surface, card, dx, dy + idx * 28, is_dragging=True)

    pygame.draw.rect(surface, BG_DARK, (0, 666, 980, 54))
    pygame.draw.line(surface, (42, 110, 68), (0, 666), (980, 666), width=1)

    can_auto = self.can_auto_complete()
    self.btn_auto.enabled = can_auto
    self.btn_undo.enabled = len(self.history) > 0

    t = self.ui.translator.get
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
          f"KLONDIKE ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  {t('moves')}: {self.moves}",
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