import copy
import pygame
from settings import DIFFICULTY_SHORT
from solvable import generate_spider_deal
from ui import BG_DARK, Button, CARD_H, CARD_W, Card, HINT_HIGHLIGHT


class SpiderGame:

  def __init__(self, renderer, settings, back_callback):
    self.ui = renderer
    self.settings = settings
    self.back_callback = back_callback
    self.btn_menu = Button(14, 674, 108, 36, "← Valikko")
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
    self.score = 500
    self.start_ticks = pygame.time.get_ticks()
    self.elapsed_seconds = 0
    self.completed_suits = []
    self.won = False
    self.game_over = False
    self.warning_timer = 0
    self.history = []

    self.tableau, self.stock = generate_spider_deal(self.settings.difficulty)
    self.selected_cards = []
    self.selected_source = None

    self.dragging_cards = []
    self.drag_source = None
    self.drag_offset = (0, 0)
    self.mouse_down_pos = None
    self.hint_data = None
    self.check_game_state()

  def _add_score(self, delta):
    self.score = max(0, self.score + delta)

  def clear_hint(self):
    self.hint_data = None

  def is_valid_sequence(self, cards):
    for i in range(len(cards) - 1):
      if not cards[i].face_up or not cards[i + 1].face_up:
        return False
      if cards[i].suit != cards[i + 1].suit:
        return False
      if cards[i].rank != cards[i + 1].rank + 1:
        return False
    return True

  def find_available_move(self):
    for src_idx, col in enumerate(self.tableau):
      for row_idx in range(len(col) - 1, -1, -1):
        seq = col[row_idx:]
        if not self.is_valid_sequence(seq):
          break
        if (
            row_idx > 0
            and col[row_idx - 1].face_up
            and col[row_idx - 1].suit == seq[0].suit
            and col[row_idx - 1].rank == seq[0].rank + 1
        ):
          continue

        card = seq[0]
        for dst_idx, dst_col in enumerate(self.tableau):
          if src_idx == dst_idx:
            continue
          if not dst_col and row_idx == 0:
            continue
          if not dst_col or dst_col[-1].rank == card.rank + 1:
            t_rect = (
                dst_col[-1].rect
                if dst_col
                else pygame.Rect(25 + dst_idx * 94, 165, CARD_W, CARD_H)
            )
            return {
                "cards": seq,
                "target_rect": t_rect,
                "text": f"Vihje: {card} sarakkeeseen {dst_idx + 1}",
            }

    if self.stock:
      if all(len(c) > 0 for c in self.tableau):
        return {
            "cards": [],
            "target_rect": pygame.Rect(30, 22, CARD_W, CARD_H),
            "text": "Vihje: Jaa uusi rivi pakasta",
        }
      total_cards = sum(len(c) for c in self.tableau)
      if total_cards >= 10:
        for src_idx, col in enumerate(self.tableau):
          if len(col) > 1:
            for dst_idx, dst_col in enumerate(self.tableau):
              if not dst_col:
                return {
                    "cards": [col[-1]],
                    "target_rect": pygame.Rect(
                        25 + dst_idx * 94, 165, CARD_W, CARD_H
                    ),
                    "text": f"Vihje: Siirrä {col[-1]} tyhjään sarakkeeseen",
                }

    return None

  def check_game_state(self):
    if len(self.completed_suits) == 8:
      if not self.won:
        time_bonus = max(0, 500 - self.elapsed_seconds)
        self._add_score(time_bonus)
      self.won = True
      return
    if self.find_available_move() is None:
      self.game_over = True

  def trigger_hint(self):
    if self.won or self.game_over:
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
        list(self.completed_suits),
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
        self.completed_suits,
        self.moves,
        prev_score,
    ) = self.history.pop()
    self.score = max(0, prev_score - 15)
    self.won = False
    self.game_over = False
    self.clear_selection()
    self.clear_hint()
    self.dragging_cards = []
    self.drag_source = None

  def clear_selection(self):
    self.selected_cards = []
    self.selected_source = None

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

    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
      pos = event.pos
      self.mouse_down_pos = pos

      if self.btn_menu.is_clicked(pos):
        self.back_callback()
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

      if pygame.Rect(30, 22, CARD_W, CARD_H).collidepoint(pos) and self.stock:
        self.clear_selection()
        if any(len(col) == 0 for col in self.tableau):
          self.warning_timer = 120
          return
        self.save_state()
        self.clear_hint()
        for col in self.tableau:
          c = self.stock.pop()
          c.face_up = True
          col.append(c)
        self.moves += 1
        self._add_score(-1)
        self.check_completed_runs()
        self.check_game_state()
        return

      if self.selected_cards:
        if self.selected_cards[0].rect.collidepoint(pos):
          self.clear_selection()
          return

        self.try_move(self.selected_cards, self.selected_source, pos)
        self.clear_selection()
        return

      for col_idx, col in enumerate(self.tableau):
        for row_idx in range(len(col) - 1, -1, -1):
          c = col[row_idx]
          if c.face_up and c.rect.collidepoint(pos):
            seq = col[row_idx:]
            if self.is_valid_sequence(seq):
              self.dragging_cards = seq
              self.drag_source = (col_idx, row_idx)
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
    src_col_idx, start_idx = source
    bottom_card = cards[0]

    for col_idx in range(10):
      if col_idx == src_col_idx:
        continue
      col = self.tableau[col_idx]
      target_rect = (
          col[-1].rect.inflate(15, 45)
          if col
          else pygame.Rect(25 + col_idx * 94, 165, CARD_W, CARD_H)
      )
      if target_rect.collidepoint(pos):
        if not col or col[-1].rank == bottom_card.rank + 1:
          self.save_state()
          self.clear_hint()
          del self.tableau[src_col_idx][start_idx:]
          flipped = False
          if (
              self.tableau[src_col_idx]
              and not self.tableau[src_col_idx][-1].face_up
          ):
            self.tableau[src_col_idx][-1].face_up = True
            flipped = True
          col.extend(cards)
          self.moves += 1
          self._add_score(-1 + (5 if flipped else 0))
          self.check_completed_runs()
          self.check_game_state()
          return True
    return False

  def check_completed_runs(self):
    for col in self.tableau:
      if len(col) >= 13:
        last_13 = col[-13:]
        if (
            self.is_valid_sequence(last_13)
            and last_13[0].rank == 13
            and last_13[-1].rank == 1
        ):
          suit = last_13[0].suit
          del col[-13:]
          flipped = False
          if col and not col[-1].face_up:
            col[-1].face_up = True
            flipped = True
          self.completed_suits.append(suit)
          self._add_score(100 + (5 if flipped else 0))

  def draw(self, surface):
    if not (self.won or self.game_over):
      self.elapsed_seconds = (pygame.time.get_ticks() - self.start_ticks) // 1000

    real_mouse = pygame.mouse.get_pos()
    board_mouse = (-100, -100) if (self.won or self.game_over) else real_mouse
    actively_dragging = self.is_actively_dragged()
    hint_cards = self.hint_data["cards"] if self.hint_data else []

    stock_hint = (
        self.hint_data is not None
        and self.hint_data["target_rect"] == pygame.Rect(30, 22, CARD_W, CARD_H)
    )
    deals = len(self.stock) // 10
    if deals > 0:
      self.ui.draw_card(
          surface, Card("♠", 1, False), 30, 22, is_hint=stock_hint
      )
      lbl = self.ui.font_ui.render(f"Jaa ({deals})", True, (255, 255, 255))
      surface.blit(
          lbl, lbl.get_rect(center=(30 + CARD_W // 2, 22 + CARD_H // 2))
      )
    else:
      self.ui.draw_empty_slot(surface, 30, 22, "Tyhjä")

    for i in range(8):
      x = 200 + i * 94
      if i < len(self.completed_suits):
        self.ui.draw_card(
            surface, Card(self.completed_suits[i], 13, True), x, 22
        )
      else:
        self.ui.draw_empty_slot(surface, x, 22, "K-A")

    for col_idx, col in enumerate(self.tableau):
      x = 25 + col_idx * 94
      self.ui.draw_empty_slot(surface, x, 165)
      step = min(25, 380 // max(1, len(col)))
      for row_idx, card in enumerate(col):
        if actively_dragging and card in self.dragging_cards:
          continue
        y = 165 + row_idx * step
        is_sel = card in self.selected_cards
        self.ui.draw_card(
            surface,
            card,
            x,
            y,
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
        dy = board_mouse[1] - self.drag_offset[1] + idx * 25
        self.ui.draw_card(surface, card, dx, dy, is_dragging=True)

    if self.warning_timer > 0:
      self.warning_timer -= 1
      warn = self.ui.font_ui.render(
          "Täytä tyhjät sarakkeet ennen jakoa!", True, (255, 100, 100)
      )
      surface.blit(warn, warn.get_rect(center=(490, 642)))

    # Alapalkki (y = 664..720)
    pygame.draw.rect(surface, BG_DARK, (0, 664, 980, 56))
    locked = self.won or self.game_over
    self.btn_menu.enabled = not locked
    self.btn_undo.enabled = len(self.history) > 0 and not locked
    self.btn_hint.enabled = not locked
    self.btn_new.enabled = not locked

    self.btn_menu.draw(surface, self.ui.font_ui, board_mouse)
    self.btn_hint.draw(surface, self.ui.font_ui, board_mouse)
    self.btn_undo.draw(surface, self.ui.font_ui, board_mouse)
    self.btn_new.draw(surface, self.ui.font_ui, board_mouse)

    diff_lbl = DIFFICULTY_SHORT[self.settings.difficulty]
    time_str = self.ui.format_time(self.elapsed_seconds)
    if self.hint_data:
      title = self.ui.font_sub.render(
          f"{self.hint_data['text']}  |  ⏱ {time_str}  |  ★ {self.score} p",
          True,
          HINT_HIGHLIGHT,
      )
    else:
      title = self.ui.font_sub.render(
          f"SPIDER ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  Siirrot: {self.moves}",
          True,
          (220, 240, 225),
      )
    surface.blit(title, title.get_rect(center=(360, 692)))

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