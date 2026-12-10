import copy
import pygame
from settings import DIFFICULTY_SHORT
from solvable import generate_klondike_deal
from ui import BG_DARK, Button, CARD_H, CARD_W, Card, HINT_HIGHLIGHT


class KlondikeGame:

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

    self.tableau, self.stock = generate_klondike_deal(
        self.settings.difficulty, self.settings.klondike_draw_count
    )
    self.waste = []
    self.visible_waste_count = 0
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

  @property
  def allow_any_empty_slot(self):
    return self.settings.difficulty == "easy"

  def can_auto_complete(self):
    if self.won or self.game_over or self.auto_completing:
      return False
    if self.stock or len(self.waste) > 1:
      return False
    for col in self.tableau:
      for card in col:
        if not card.face_up:
          return False
    return sum(len(f) for f in self.foundations) < 52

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
    if self.waste:
      f_idx = self.can_card_go_to_foundation(self.waste[-1])
      if f_idx is not None:
        self.foundations[f_idx].append(self.waste.pop())
        self.visible_waste_count = 0
        self.moves += 1
        self._add_score(10)
        return True

    candidates = []
    for col_idx, col in enumerate(self.tableau):
      if col:
        f_idx = self.can_card_go_to_foundation(col[-1])
        if f_idx is not None:
          candidates.append((col[-1].rank, col_idx, f_idx))

    if candidates:
      candidates.sort(key=lambda item: item[0])
      _, col_idx, f_idx = candidates[0]
      self.foundations[f_idx].append(self.tableau[col_idx].pop())
      self.moves += 1
      self._add_score(10)
      return True

    self.auto_completing = False
    self.check_game_state()
    return False

  def clear_hint(self):
    self.hint_data = None

  def can_card_go_to_foundation(self, card):
    for i, f_pile in enumerate(self.foundations):
      if (not f_pile and card.rank == 1) or (
          f_pile
          and f_pile[-1].suit == card.suit
          and f_pile[-1].rank == card.rank - 1
      ):
        return i
    return None

  def can_card_go_to_tableau(self, card, exclude_col=-1):
    for col_idx, col in enumerate(self.tableau):
      if col_idx == exclude_col:
        continue
      if (not col and (self.allow_any_empty_slot or card.rank == 13)) or (
          col
          and col[-1].face_up
          and col[-1].color != card.color
          and col[-1].rank == card.rank + 1
      ):
        return col_idx
    return None

  def find_available_move(self):
    if self.waste:
      top_w = self.waste[-1]
      f_idx = self.can_card_go_to_foundation(top_w)
      if f_idx is not None:
        return {
            "cards": [top_w],
            "target_rect": pygame.Rect(465 + f_idx * 115, 25, CARD_W, CARD_H),
            "text": f"Vihje: {top_w} maapinoon",
        }

    for col in self.tableau:
      if col and col[-1].face_up:
        top_c = col[-1]
        f_idx = self.can_card_go_to_foundation(top_c)
        if f_idx is not None:
          return {
              "cards": [top_c],
              "target_rect": pygame.Rect(465 + f_idx * 115, 25, CARD_W, CARD_H),
              "text": f"Vihje: {top_c} maapinoon",
          }

    if self.waste:
      top_w = self.waste[-1]
      t_col = self.can_card_go_to_tableau(top_w)
      if t_col is not None:
        col = self.tableau[t_col]
        t_rect = (
            col[-1].rect
            if col
            else pygame.Rect(45 + t_col * 130, 180, CARD_W, CARD_H)
        )
        return {
            "cards": [top_w],
            "target_rect": t_rect,
            "text": f"Vihje: {top_w} sarakkeeseen {t_col + 1}",
        }

    for col_idx, col in enumerate(self.tableau):
      for row_idx, card in enumerate(col):
        if not card.face_up:
          continue
        if row_idx == 0 and (card.rank == 13 or self.allow_any_empty_slot):
          continue
        if row_idx > 0 and col[row_idx - 1].face_up:
          continue

        t_col = self.can_card_go_to_tableau(card, exclude_col=col_idx)
        if t_col is not None:
          dest = self.tableau[t_col]
          t_rect = (
              dest[-1].rect
              if dest
              else pygame.Rect(45 + t_col * 130, 180, CARD_W, CARD_H)
          )
          return {
              "cards": col[row_idx:],
              "target_rect": t_rect,
              "text": f"Vihje: {card} sarakkeeseen {t_col + 1}",
          }

    all_deck = list(self.stock) + list(self.waste)
    if all_deck:
      draw_n = self.settings.klondike_draw_count
      reachable = set()
      if draw_n == 1:
        reachable = set(all_deck)
      else:
        sim_stock = list(self.stock)
        sim_waste = list(self.waste)
        for _ in range(len(all_deck) + 5):
          if sim_stock:
            n = min(draw_n, len(sim_stock))
            for _ in range(n):
              sim_waste.append(sim_stock.pop())
            if sim_waste:
              reachable.add(sim_waste[-1])
          elif sim_waste:
            while sim_waste:
              sim_stock.append(sim_waste.pop())

      for c in reachable:
        if (
            self.can_card_go_to_foundation(c) is not None
            or self.can_card_go_to_tableau(c) is not None
        ):
          return {
              "cards": [],
              "target_rect": pygame.Rect(45, 25, CARD_W, CARD_H),
              "text": "Vihje: Nosta kortti pakasta",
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
    state = (
        copy.deepcopy(self.tableau),
        copy.deepcopy(self.stock),
        copy.deepcopy(self.waste),
        copy.deepcopy(self.foundations),
        self.visible_waste_count,
        self.moves,
        self.score,
    )
    self.history.append(state)

  def undo(self):
    if not self.history:
      return
    (
        self.tableau,
        self.stock,
        self.waste,
        self.foundations,
        self.visible_waste_count,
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

  def auto_move_to_foundation(self, pos):
    target_card = None
    source = None

    if self.waste and self.waste[-1].rect.collidepoint(pos):
      target_card = self.waste[-1]
      source = ("waste", 0, 0)

    if target_card is None:
      for col_idx, col in enumerate(self.tableau):
        if col and col[-1].face_up and col[-1].rect.collidepoint(pos):
          target_card = col[-1]
          source = ("tableau", col_idx, len(col) - 1)
          break

    if target_card is None:
      return False

    f_idx = self.can_card_go_to_foundation(target_card)
    if f_idx is not None:
      self.save_state()
      flipped = self.remove_from_source(source)
      self.foundations[f_idx].append(target_card)
      self.moves += 1
      self._add_score(10 + (5 if flipped else 0))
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

      stock_rect = pygame.Rect(45, 25, CARD_W, CARD_H)
      if stock_rect.collidepoint(pos):
        self.clear_selection()
        self.clear_hint()
        if self.stock:
          self.save_state()
          draw_n = min(self.settings.klondike_draw_count, len(self.stock))
          for _ in range(draw_n):
            c = self.stock.pop()
            c.face_up = True
            self.waste.append(c)
          self.visible_waste_count = draw_n
          self.moves += 1
          self.check_game_state()
        elif self.waste:
          self.save_state()
          while self.waste:
            c = self.waste.pop()
            c.face_up = False
            self.stock.append(c)
          self.visible_waste_count = 0
          self.moves += 1
          self._add_score(-20)
          self.check_game_state()
        return

      if self.selected_cards:
        if self.selected_cards[0].rect.collidepoint(pos):
          self.clear_selection()
          return

        self.try_move(self.selected_cards, self.selected_source, pos)
        self.clear_selection()
        return

      if self.waste and self.waste[-1].rect.collidepoint(pos):
        c = self.waste[-1]
        self.dragging_cards = [c]
        self.drag_source = ("waste", 0, 0)
        self.drag_offset = (pos[0] - c.rect.x, pos[1] - c.rect.y)
        return

      for col_idx, col in enumerate(self.tableau):
        for row_idx in range(len(col) - 1, -1, -1):
          c = col[row_idx]
          if c.face_up and c.rect.collidepoint(pos):
            self.dragging_cards = col[row_idx:]
            self.drag_source = ("tableau", col_idx, row_idx)
            self.drag_offset = (pos[0] - c.rect.x, pos[1] - c.rect.y)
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

  def try_move(self, cards, source, pos):
    card = cards[0]
    moved = False
    points = 0

    if len(cards) == 1:
      for f_idx in range(4):
        f_rect = pygame.Rect(465 + f_idx * 115, 25, CARD_W, CARD_H)
        if f_rect.collidepoint(pos):
          f_pile = self.foundations[f_idx]
          if (not f_pile and card.rank == 1) or (
              f_pile
              and f_pile[-1].suit == card.suit
              and f_pile[-1].rank == card.rank - 1
          ):
            self.save_state()
            flipped = self.remove_from_source(source)
            f_pile.append(card)
            moved = True
            points = 10 + (5 if flipped else 0)
            break

    if not moved:
      for col_idx in range(7):
        if source[0] == "tableau" and source[1] == col_idx:
          continue
        col = self.tableau[col_idx]
        target_rect = (
            col[-1].rect.inflate(20, 40)
            if col
            else pygame.Rect(45 + col_idx * 130, 180, CARD_W, CARD_H)
        )
        if target_rect.collidepoint(pos):
          if (not col and (self.allow_any_empty_slot or card.rank == 13)) or (
              col
              and col[-1].face_up
              and col[-1].color != card.color
              and col[-1].rank == card.rank + 1
          ):
            self.save_state()
            flipped = self.remove_from_source(source)
            col.extend(cards)
            moved = True
            if source[0] == "waste":
              points += 5
            if flipped:
              points += 5
            break

    if moved:
      self.moves += 1
      self._add_score(points)
      self.clear_hint()
      self.check_game_state()

    return moved

  def remove_from_source(self, source):
    src_type, col_idx, row_idx = source
    if src_type == "waste":
      self.waste.pop()
      self.visible_waste_count = max(0, self.visible_waste_count - 1)
      return False
    elif src_type == "tableau":
      del self.tableau[col_idx][row_idx:]
      if self.tableau[col_idx] and not self.tableau[col_idx][-1].face_up:
        self.tableau[col_idx][-1].face_up = True
        return True
    return False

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

    stock_hint = (
        self.hint_data is not None
        and self.hint_data["target_rect"] == pygame.Rect(45, 25, CARD_W, CARD_H)
    )
    if self.stock:
      self.ui.draw_card(
          surface,
          Card("♠", 1, False),
          45,
          25,
          is_hovered=pygame.Rect(45, 25, CARD_W, CARD_H).collidepoint(
              board_mouse
          ),
          is_hint=stock_hint,
      )
      cnt = self.ui.font_ui.render(str(len(self.stock)), True, (255, 255, 255))
      surface.blit(
          cnt, cnt.get_rect(center=(45 + CARD_W // 2, 25 + CARD_H // 2))
      )
    else:
      self.ui.draw_empty_slot(surface, 45, 25, "↻", is_hint=stock_hint)

    self.ui.draw_empty_slot(surface, 155, 25)
    if self.waste:
      show_n = (
          max(1, self.visible_waste_count)
          if self.settings.klondike_draw_count > 1
          else 1
      )
      shown_cards = self.waste[-show_n:]
      for idx, card in enumerate(shown_cards):
        if actively_dragging and card in self.dragging_cards:
          continue
        wx = 155 + idx * 24
        is_top = card == self.waste[-1]
        is_hov = is_top and card.rect.collidepoint(board_mouse)
        is_sel = card in self.selected_cards
        self.ui.draw_card(
            surface,
            card,
            wx,
            25,
            is_hovered=is_hov,
            is_selected=is_sel,
            is_hint=(card in hint_cards),
        )

    for i in range(4):
      x = 465 + i * 115
      self.ui.draw_empty_slot(surface, x, 25, "A")
      if self.foundations[i]:
        self.ui.draw_card(surface, self.foundations[i][-1], x, 25)

    slot_label = "*" if self.allow_any_empty_slot else "K"
    for col_idx, col in enumerate(self.tableau):
      x = 45 + col_idx * 130
      self.ui.draw_empty_slot(surface, x, 180, slot_label)
      for row_idx, card in enumerate(col):
        if actively_dragging and card in self.dragging_cards:
          continue
        y = 180 + row_idx * 27
        is_hov = (
            card.face_up
            and row_idx == len(col) - 1
            and card.rect.collidepoint(board_mouse)
        )
        is_sel = card in self.selected_cards
        self.ui.draw_card(
            surface,
            card,
            x,
            y,
            is_hovered=is_hov,
            is_selected=is_sel,
            is_hint=(card in hint_cards),
        )

    if self.hint_data and self.hint_data["target_rect"] and not stock_hint:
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
          f"KLONDIKE ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  Siirrot: {self.moves}",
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