import copy
import pygame
from settings import DIFFICULTY_SHORT
from solvable import generate_freecell_deal
from ui import BG_DARK, Button, CARD_H, CARD_W, Card, HINT_HIGHLIGHT


class FreeCellGame:

  def __init__(self, renderer, settings, back_callback):
    self.ui = renderer
    self.settings = settings
    self.back_callback = back_callback
    self.btn_menu = Button(14, 674, 108, 36, "← Valikko")
    self.btn_auto = Button(
        482,
        674,
        102,
        36,
        "✨ Kerää",
        bg=(210, 145, 25),
        hover_bg=(235, 165, 35),
    )
    self.btn_hint = Button(
        592, 674, 102, 36, "💡 Vihje", bg=(35, 130, 75), hover_bg=(48, 165, 95)
    )
    self.btn_undo = Button(
        702,
        674,
        118,
        36,
        "↩ Peruuta",
        bg=(165, 115, 25),
        hover_bg=(195, 140, 35),
    )
    self.btn_new = Button(
        828,
        674,
        138,
        36,
        "Uusi peli",
        bg=(28, 78, 158),
        hover_bg=(40, 100, 195),
    )
    self.end_buttons = (None, None, None)
    self.new_game()

  def new_game(self):
    self.ui.victory_cascade.stop()
    self.moves = 0
    self.score = 0
    self.start_ticks = pygame.time.get_ticks()
    self.elapsed_seconds = 0
    self.won = False
    self.game_over = False
    self.auto_completing = False
    self.auto_timer = 0
    self.history = []

    self.tableau, fc_count = generate_freecell_deal(self.settings.difficulty)
    self.freecells = [None] * fc_count
    self.foundations = [[] for _ in range(4)]

    self.selected_cards = []
    self.selected_source = None
    self.dragging_cards = []
    self.drag_source = None
    self.drag_offset = (0, 0)
    self.mouse_down_pos = None

    self.last_click_time = 0
    self.last_click_pos = (0, 0)
    self.hint_data = None
    self.check_game_state()

  def _add_score(self, delta):
    self.score = max(0, self.score + delta)

  def _fc_x(self, idx):
    step = 92 if len(self.freecells) == 5 else 102
    return 30 + idx * step

  def can_auto_complete(self):
    if self.won or self.game_over or self.auto_completing:
      return False
    if sum(len(f) for f in self.foundations) >= 52:
      return False
    for col in self.tableau:
      for i in range(len(col) - 1):
        if col[i].rank < col[i + 1].rank:
          return False
    return True

  def start_auto_complete(self):
    if not self.can_auto_complete():
      return
    self.save_state()
    self.clear_selection()
    self.clear_hint()
    self.dragging_cards = []
    self.auto_completing = True
    self.auto_timer = 0

  def step_auto_complete(self):
    candidates = []
    for fc_idx, card in enumerate(self.freecells):
      if card:
        f_idx = self.find_foundation_idx(card)
        if f_idx is not None:
          candidates.append((card.rank, "fc", fc_idx, f_idx))

    for col_idx, col in enumerate(self.tableau):
      if col:
        f_idx = self.find_foundation_idx(col[-1])
        if f_idx is not None:
          candidates.append((col[-1].rank, "col", col_idx, f_idx))

    if candidates:
      candidates.sort(key=lambda item: item[0])
      _, kind, src_idx, f_idx = candidates[0]
      if kind == "fc":
        card = self.freecells[src_idx]
        self.freecells[src_idx] = None
      else:
        card = self.tableau[src_idx].pop()
      self.foundations[f_idx].append(card)
      self.moves += 1
      self._add_score(15)
      return True

    self.auto_completing = False
    self.check_game_state()
    return False

  def clear_hint(self):
    self.hint_data = None

  def find_foundation_idx(self, card):
    for i, pile in enumerate(self.foundations):
      if (not pile and card.rank == 1) or (
          pile and pile[-1].suit == card.suit and pile[-1].rank == card.rank - 1
      ):
        return i
    return None

  def find_available_move(self):
    for card in self.freecells:
      if card:
        f_idx = self.find_foundation_idx(card)
        if f_idx is not None:
          return {
              "cards": [card],
              "target_rect": pygame.Rect(535 + f_idx * 102, 22, CARD_W, CARD_H),
              "text": f"Vihje: {card} maapinoon",
          }

    for col in self.tableau:
      if col:
        f_idx = self.find_foundation_idx(col[-1])
        if f_idx is not None:
          return {
              "cards": [col[-1]],
              "target_rect": pygame.Rect(535 + f_idx * 102, 22, CARD_W, CARD_H),
              "text": f"Vihje: {col[-1]} maapinoon",
          }

    for card in self.freecells:
      if not card:
        continue
      for col_idx, col in enumerate(self.tableau):
        if not col or (
            col[-1].color != card.color and col[-1].rank == card.rank + 1
        ):
          t_rect = (
              col[-1].rect
              if col
              else pygame.Rect(42 + col_idx * 114, 175, CARD_W, CARD_H)
          )
          return {
              "cards": [card],
              "target_rect": t_rect,
              "text": f"Vihje: {card} sarakkeeseen {col_idx + 1}",
          }

    for src_idx, col in enumerate(self.tableau):
      for row_idx in range(len(col) - 1, -1, -1):
        seq = col[row_idx:]
        if not self.is_valid_run(seq):
          break
        card = seq[0]
        for dst_idx, dst_col in enumerate(self.tableau):
          if src_idx == dst_idx:
            continue
          is_empty = len(dst_col) == 0
          if is_empty and row_idx == 0:
            continue
          if len(seq) <= self.max_movable_cards(is_empty):
            if is_empty or (
                dst_col[-1].color != card.color
                and dst_col[-1].rank == card.rank + 1
            ):
              t_rect = (
                  dst_col[-1].rect
                  if dst_col
                  else pygame.Rect(42 + dst_idx * 114, 175, CARD_W, CARD_H)
              )
              return {
                  "cards": seq,
                  "target_rect": t_rect,
                  "text": f"Vihje: {card} sarakkeeseen {dst_idx + 1}",
              }

    for fc_idx, fc in enumerate(self.freecells):
      if fc is None:
        for col_idx, col in enumerate(self.tableau):
          if col:
            return {
                "cards": [col[-1]],
                "target_rect": pygame.Rect(
                    self._fc_x(fc_idx), 22, CARD_W, CARD_H
                ),
                "text": f"Vihje: {col[-1]} vapaaseen apuruutuun",
            }

    return None

  def check_game_state(self):
    if sum(len(f) for f in self.foundations) == 52:
      if not self.won:
        time_bonus = max(0, 400 - self.elapsed_seconds)
        self._add_score(time_bonus)
      self.won = True
      self.auto_completing = False
      return
    if self.find_available_move() is None:
      self.game_over = True

  def trigger_hint(self):
    if self.won or self.game_over or self.auto_completing:
      return
    self.clear_selection()
    self.hint_data = self.find_available_move()
    if self.hint_data is None:
      self.game_over = True
    else:
      self._add_score(-2)

  def save_state(self):
    self.history.append((
        copy.deepcopy(self.freecells),
        copy.deepcopy(self.foundations),
        copy.deepcopy(self.tableau),
        self.moves,
        self.score,
    ))

  def undo(self):
    if not self.history:
      return
    (
        self.freecells,
        self.foundations,
        self.tableau,
        self.moves,
        prev_score,
    ) = self.history.pop()
    self.score = max(0, prev_score - 15)
    self.won = False
    self.game_over = False
    self.auto_completing = False
    self.clear_selection()
    self.clear_hint()
    self.dragging_cards = []
    self.drag_source = None

  def clear_selection(self):
    self.selected_cards = []
    self.selected_source = None

  def is_valid_run(self, cards):
    for i in range(len(cards) - 1):
      if cards[i].color == cards[i + 1].color:
        return False
      if cards[i].rank != cards[i + 1].rank + 1:
        return False
    return True

  def max_movable_cards(self, target_col_is_empty=False):
    empty_fc = sum(1 for c in self.freecells if c is None)
    empty_cols = sum(1 for col in self.tableau if len(col) == 0)
    if target_col_is_empty and empty_cols > 0:
      empty_cols -= 1
    return (1 + empty_fc) * (2**empty_cols)

  def auto_move_to_foundation(self, pos):
    target_card = None
    source = None

    for i, card in enumerate(self.freecells):
      if card and card.rect.collidepoint(pos):
        target_card = card
        source = ("freecell", i, 0)
        break

    if target_card is None:
      for col_idx, col in enumerate(self.tableau):
        if col and col[-1].rect.collidepoint(pos):
          target_card = col[-1]
          source = ("tableau", col_idx, len(col) - 1)
          break

    if target_card is None:
      return False

    f_idx = self.find_foundation_idx(target_card)
    if f_idx is not None:
      self.save_state()
      self.remove_from_source(source)
      self.foundations[f_idx].append(target_card)
      self.moves += 1
      self._add_score(15)
      self.clear_selection()
      self.clear_hint()
      self.dragging_cards = []
      self.drag_source = None
      self.check_game_state()
      return True

    return False

  def handle_event(self, event):
    if self.won or self.game_over:
      if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        pos = event.pos
        btn_new, btn_quit, btn_undo = self.end_buttons
        if btn_new and btn_new.is_clicked(pos):
          self.new_game()
        elif btn_quit and btn_quit.is_clicked(pos):
          self.back_callback()
        elif btn_undo and btn_undo.is_clicked(pos):
          self.undo()
      return

    if event.type == pygame.KEYDOWN:
      if event.key == pygame.K_z and (
          event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META)
      ):
        self.undo()
        return
      if event.key == pygame.K_h:
        self.trigger_hint()
        return
      if event.key == pygame.K_a:
        self.start_auto_complete()
        return

    if event.type == pygame.MOUSEBUTTONDOWN:
      pos = event.pos

      if event.button == 3 and not self.auto_completing:
        self.auto_move_to_foundation(pos)
        return

      if event.button != 1:
        return

      if self.btn_menu.is_clicked(pos):
        self.back_callback()
        return
      if self.btn_auto.is_clicked(pos):
        self.start_auto_complete()
        return
      if self.btn_hint.is_clicked(pos):
        self.trigger_hint()
        return
      if self.btn_undo.is_clicked(pos):
        self.undo()
        return
      if self.btn_new.is_clicked(pos):
        self.new_game()
        return
      if self.auto_completing:
        return

      now = pygame.time.get_ticks()
      dx_click = pos[0] - self.last_click_pos[0]
      dy_click = pos[1] - self.last_click_pos[1]
      is_double_click = (
          now - self.last_click_time < 350
          and (dx_click * dx_click + dy_click * dy_click) ** 0.5 < 10
      )
      self.last_click_time = now
      self.last_click_pos = pos

      if is_double_click:
        if self.auto_move_to_foundation(pos):
          self.last_click_time = 0
          return

      self.mouse_down_pos = pos

      if self.selected_cards:
        if self.selected_cards[0].rect.collidepoint(pos):
          self.clear_selection()
          return
        self.try_move(self.selected_cards, self.selected_source, pos)
        self.clear_selection()
        return

      for i, card in enumerate(self.freecells):
        if card and card.rect.collidepoint(pos):
          self.dragging_cards = [card]
          self.drag_source = ("freecell", i, 0)
          self.drag_offset = (pos[0] - card.rect.x, pos[1] - card.rect.y)
          return

      for col_idx, col in enumerate(self.tableau):
        for row_idx in range(len(col) - 1, -1, -1):
          card = col[row_idx]
          if card.rect.collidepoint(pos):
            seq = col[row_idx:]
            if self.is_valid_run(seq) and len(seq) <= self.max_movable_cards(
                False
            ):
              self.dragging_cards = seq
              self.drag_source = ("tableau", col_idx, row_idx)
              self.drag_offset = (pos[0] - card.rect.x, pos[1] - card.rect.y)
            return

    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
      if self.dragging_cards:
        dist = 0
        if self.mouse_down_pos:
          dx = event.pos[0] - self.mouse_down_pos[0]
          dy = event.pos[1] - self.mouse_down_pos[1]
          dist = (dx * dx + dy * dy) ** 0.5

        if dist < 6:
          self.selected_cards = list(self.dragging_cards)
          self.selected_source = self.drag_source
        else:
          self.try_move(self.dragging_cards, self.drag_source, event.pos)

        self.dragging_cards = []
        self.drag_source = None
        self.mouse_down_pos = None

  def is_actively_dragged(self):
    if not self.dragging_cards or not self.mouse_down_pos:
      return False
    mx, my = pygame.mouse.get_pos()
    dx = mx - self.mouse_down_pos[0]
    dy = my - self.mouse_down_pos[1]
    return (dx * dx + dy * dy) ** 0.5 >= 6

  def remove_from_source(self, source):
    src_type, idx, row_idx = source
    if src_type == "freecell":
      self.freecells[idx] = None
    elif src_type == "tableau":
      del self.tableau[idx][row_idx:]

  def try_move(self, cards, source, pos):
    card = cards[0]
    moved = False
    points = 0

    if len(cards) == 1:
      for i in range(len(self.freecells)):
        fc_rect = pygame.Rect(self._fc_x(i), 22, CARD_W, CARD_H)
        if fc_rect.collidepoint(pos) and self.freecells[i] is None:
          self.save_state()
          self.remove_from_source(source)
          self.freecells[i] = card
          moved = True
          break

    if not moved and len(cards) == 1:
      for i in range(4):
        f_rect = pygame.Rect(535 + i * 102, 22, CARD_W, CARD_H)
        if f_rect.collidepoint(pos):
          pile = self.foundations[i]
          if (not pile and card.rank == 1) or (
              pile
              and pile[-1].suit == card.suit
              and pile[-1].rank == card.rank - 1
          ):
            self.save_state()
            self.remove_from_source(source)
            pile.append(card)
            moved = True
            points = 15
            break

    if not moved:
      for col_idx in range(8):
        if source[0] == "tableau" and source[1] == col_idx:
          continue
        col = self.tableau[col_idx]
        target_rect = (
            col[-1].rect.inflate(18, 45)
            if col
            else pygame.Rect(42 + col_idx * 114, 175, CARD_W, CARD_H)
        )
        if target_rect.collidepoint(pos):
          is_empty = len(col) == 0
          if len(cards) <= self.max_movable_cards(is_empty):
            if is_empty or (
                col[-1].color != card.color and col[-1].rank == card.rank + 1
            ):
              self.save_state()
              self.remove_from_source(source)
              col.extend(cards)
              moved = True
              points = 5
              break

    if moved:
      self.moves += 1
      self._add_score(points)
      self.clear_hint()
      self.check_game_state()
    return moved

  def draw(self, surface):
    if not (self.won or self.game_over):
      self.elapsed_seconds = (pygame.time.get_ticks() - self.start_ticks) // 1000

    if self.auto_completing:
      self.auto_timer += 1
      if self.auto_timer >= 4:
        self.auto_timer = 0
        if not self.step_auto_complete() or sum(
            len(f) for f in self.foundations
        ) == 52:
          self.auto_completing = False
          self.check_game_state()

    real_mouse = pygame.mouse.get_pos()
    board_mouse = (-100, -100) if (self.won or self.game_over) else real_mouse
    actively_dragging = self.is_actively_dragged()
    hint_cards = self.hint_data["cards"] if self.hint_data else []

    for i in range(len(self.freecells)):
      x = self._fc_x(i)
      self.ui.draw_empty_slot(surface, x, 22, "VAPAA")
      card = self.freecells[i]
      if card and not (actively_dragging and card in self.dragging_cards):
        is_sel = card in self.selected_cards
        is_hov = card.rect.collidepoint(board_mouse)
        self.ui.draw_card(
            surface,
            card,
            x,
            22,
            is_hovered=is_hov,
            is_selected=is_sel,
            is_hint=(card in hint_cards),
        )

    for i in range(4):
      x = 535 + i * 102
      self.ui.draw_empty_slot(surface, x, 22, "A")
      if self.foundations[i]:
        self.ui.draw_card(surface, self.foundations[i][-1], x, 22)

    for col_idx, col in enumerate(self.tableau):
      x = 42 + col_idx * 114
      self.ui.draw_empty_slot(surface, x, 175)
      step = min(27, 360 // max(1, len(col)))
      for row_idx, card in enumerate(col):
        if actively_dragging and card in self.dragging_cards:
          continue
        y = 175 + row_idx * step
        is_sel = card in self.selected_cards
        is_hov = row_idx == len(col) - 1 and card.rect.collidepoint(board_mouse)
        self.ui.draw_card(
            surface,
            card,
            x,
            y,
            is_hovered=is_hov,
            is_selected=is_sel,
            is_hint=(card in hint_cards),
        )

    if self.hint_data and self.hint_data["target_rect"]:
      pygame.draw.rect(
          surface,
          HINT_HIGHLIGHT,
          self.hint_data["target_rect"],
          width=4,
          border_radius=10,
      )

    if actively_dragging:
      for idx, card in enumerate(self.dragging_cards):
        dx = board_mouse[0] - self.drag_offset[0]
        dy = board_mouse[1] - self.drag_offset[1] + idx * 27
        self.ui.draw_card(surface, card, dx, dy, is_dragging=True)

    # Alapalkki (y = 664..720)
    pygame.draw.rect(surface, BG_DARK, (0, 664, 980, 56))
    can_auto = self.can_auto_complete()
    locked = self.won or self.game_over
    self.btn_menu.enabled = not locked
    self.btn_auto.enabled = can_auto and not locked
    self.btn_undo.enabled = (
        len(self.history) > 0 and not self.auto_completing and not locked
    )
    self.btn_hint.enabled = not locked and not self.auto_completing
    self.btn_new.enabled = not locked

    self.btn_menu.draw(surface, self.ui.font_ui, board_mouse)
    if can_auto:
      self.btn_auto.draw(surface, self.ui.font_ui, board_mouse)
    self.btn_hint.draw(surface, self.ui.font_ui, board_mouse)
    self.btn_undo.draw(surface, self.ui.font_ui, board_mouse)
    self.btn_new.draw(surface, self.ui.font_ui, board_mouse)

    diff_lbl = DIFFICULTY_SHORT[self.settings.difficulty]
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
          f"FREECELL ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  Siirrot: {self.moves}",
          True,
          (220, 240, 225),
      )
    surface.blit(title, title.get_rect(center=(info_center_x, 692)))

    if self.won or self.game_over:
      self.end_buttons = self.ui.draw_end_overlay(
          surface,
          self.won,
          self.moves,
          self.elapsed_seconds,
          self.score,
          diff_lbl,
          real_mouse,
          can_undo=len(self.history) > 0,
      )