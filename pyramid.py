import copy
import pygame
from settings import DIFFICULTY_SHORT
from solvable import generate_pyramid_deal
from ui import BG_DARK, Button, HINT_HIGHLIGHT


class PyramidGame:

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
    self.card_w = 68
    self.card_h = 98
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
    self.history = []
    self.selected = None
    self.hint_data = None
    self.recycles_left = 1 if self.settings.difficulty == "easy" else 0
    self.cleared_rows = set()

    self.pyramid, self.stock = generate_pyramid_deal(self.settings.difficulty)
    self.waste = []
    self.check_game_state()

  def _add_score(self, delta):
    self.score = max(0, self.score + delta)

  def _check_row_bonuses(self):
    for r in range(7):
      if r not in self.cleared_rows and all(
          c is None for c in self.pyramid[r]
      ):
        self.cleared_rows.add(r)
        self._add_score(50)

  def clear_hint(self):
    self.hint_data = None

  def find_available_move(self):
    playable = []
    for r in range(6, -1, -1):
      for c in range(r + 1):
        if self.is_pyramid_card_free(r, c):
          playable.append(self.pyramid[r][c])
    if self.stock:
      playable.append(self.stock[-1])
    if self.waste:
      playable.append(self.waste[-1])

    for card in playable:
      if card.rank == 13:
        return {
            "cards": [card],
            "highlight_draw": False,
            "text": f"Vihje: Poista {card} (13)",
        }

    for i in range(len(playable)):
      for j in range(i + 1, len(playable)):
        if playable[i].rank + playable[j].rank == 13:
          return {
              "cards": [playable[i], playable[j]],
              "highlight_draw": False,
              "text": f"Vihje: Yhdistä {playable[i]} + {playable[j]} = 13",
          }

    all_deck = list(self.stock) + (
        list(reversed(self.waste)) if self.recycles_left > 0 else []
    )
    if all_deck:
      free_pyr = [
          self.pyramid[r][c]
          for r in range(7)
          for c in range(r + 1)
          if self.is_pyramid_card_free(r, c)
      ]
      for idx, d_card in enumerate(all_deck):
        if d_card.rank == 13:
          return {
              "cards": [],
              "highlight_draw": True,
              "text": "Vihje: Käännä pakasta uutta korttia",
          }
        if any(d_card.rank + p.rank == 13 for p in free_pyr):
          return {
              "cards": [],
              "highlight_draw": True,
              "text": "Vihje: Käännä pakasta uutta korttia",
          }
        if idx > 0 and d_card.rank + all_deck[idx - 1].rank == 13:
          return {
              "cards": [],
              "highlight_draw": True,
              "text": "Vihje: Käännä pakasta uutta korttia",
          }

    return None

  def check_game_state(self):
    if all(card is None for row in self.pyramid for card in row):
      if not self.won:
        time_bonus = max(0, 300 - self.elapsed_seconds)
        self._add_score(time_bonus)
      self.won = True
      return
    if self.find_available_move() is None:
      self.game_over = True

  def trigger_hint(self):
    if self.won or self.game_over:
      return
    self.selected = None
    self.hint_data = self.find_available_move()
    if self.hint_data is None:
      self.game_over = True
    else:
      self._add_score(-2)

  def save_state(self):
    self.history.append((
        copy.deepcopy(self.pyramid),
        copy.deepcopy(self.stock),
        copy.deepcopy(self.waste),
        self.moves,
        self.recycles_left,
        self.score,
        set(self.cleared_rows),
    ))

  def undo(self):
    if not self.history:
      return
    (
        self.pyramid,
        self.stock,
        self.waste,
        self.moves,
        self.recycles_left,
        prev_score,
        self.cleared_rows,
    ) = self.history.pop()
    self.score = max(0, prev_score - 15)
    self.won = False
    self.game_over = False
    self.selected = None
    self.clear_hint()

  def is_pyramid_card_free(self, r, c):
    if self.pyramid[r][c] is None:
      return False
    if r == 6:
      return True
    return (
        self.pyramid[r + 1][c] is None and self.pyramid[r + 1][c + 1] is None
    )

  def get_card_from_ref(self, ref):
    kind, r, c = ref
    if kind == "pyramid":
      return self.pyramid[r][c]
    if kind == "stock" and self.stock:
      return self.stock[-1]
    if kind == "waste" and self.waste:
      return self.waste[-1]
    return None

  def remove_card_by_ref(self, ref):
    kind, r, c = ref
    if kind == "pyramid":
      self.pyramid[r][c] = None
    elif kind == "stock" and self.stock:
      self.stock.pop()
    elif kind == "waste" and self.waste:
      self.waste.pop()

  def select_or_pair(self, ref):
    card = self.get_card_from_ref(ref)
    if not card:
      return

    if card.rank == 13:
      self.save_state()
      self.remove_card_by_ref(ref)
      self.selected = None
      self.clear_hint()
      self.moves += 1
      self._add_score(25)
      self._check_row_bonuses()
      self.check_game_state()
      return

    if self.selected is None:
      self.selected = ref
      return

    if self.selected == ref:
      self.selected = None
      return

    first_card = self.get_card_from_ref(self.selected)
    if first_card and first_card.rank + card.rank == 13:
      self.save_state()
      self.remove_card_by_ref(self.selected)
      self.remove_card_by_ref(ref)
      self.selected = None
      self.clear_hint()
      self.moves += 1
      self._add_score(25)
      self._check_row_bonuses()
      self.check_game_state()
    else:
      self.selected = ref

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

      if self.stock and self.stock[-1].rect.collidepoint(pos):
        self.select_or_pair(("stock", 0, 0))
        return

      draw_btn_rect = pygame.Rect(118, 520, 56, 40)
      if draw_btn_rect.collidepoint(pos):
        self.selected = None
        self.clear_hint()
        if self.stock:
          self.save_state()
          self.waste.append(self.stock.pop())
          self.moves += 1
          self.check_game_state()
        elif self.waste and self.recycles_left > 0:
          self.save_state()
          self.recycles_left -= 1
          while self.waste:
            self.stock.append(self.waste.pop())
          self.moves += 1
          self.check_game_state()
        return

      if self.waste and self.waste[-1].rect.collidepoint(pos):
        self.select_or_pair(("waste", 0, 0))
        return

      for r in range(6, -1, -1):
        for c in range(r + 1):
          card = self.pyramid[r][c]
          if (
              card
              and self.is_pyramid_card_free(r, c)
              and card.rect.collidepoint(pos)
          ):
            self.select_or_pair(("pyramid", r, c))
            return

      self.selected = None

  def draw(self, surface):
    if not (self.won or self.game_over):
      self.elapsed_seconds = (pygame.time.get_ticks() - self.start_ticks) // 1000

    real_mouse = pygame.mouse.get_pos()
    board_mouse = (-100, -100) if (self.won or self.game_over) else real_mouse
    hint_cards = self.hint_data["cards"] if self.hint_data else []

    gap_x = 78
    step_y = 54
    for r in range(7):
      row_width = (r + 1) * gap_x - (gap_x - self.card_w)
      start_x = (980 - row_width) // 2
      y = 30 + r * step_y
      for c in range(r + 1):
        card = self.pyramid[r][c]
        if card is None:
          continue
        x = start_x + c * gap_x
        free = self.is_pyramid_card_free(r, c)
        is_sel = self.selected == ("pyramid", r, c)
        is_hov = free and card.rect.collidepoint(board_mouse)
        self.ui.draw_card(
            surface,
            card,
            x,
            y,
            is_hovered=is_hov,
            is_selected=is_sel,
            is_hint=(card in hint_cards),
            w=self.card_w,
            h=self.card_h,
        )

    self.ui.draw_empty_slot(
        surface, 40, 495, "Tyhjä", w=self.card_w, h=self.card_h
    )
    if self.stock:
      top_s = self.stock[-1]
      is_sel = self.selected == ("stock", 0, 0)
      is_hov = top_s.rect.collidepoint(board_mouse)
      self.ui.draw_card(
          surface,
          top_s,
          40,
          495,
          is_hovered=is_hov,
          is_selected=is_sel,
          is_hint=(top_s in hint_cards),
          w=self.card_w,
          h=self.card_h,
      )
      cnt = self.ui.font_sub.render(
          f"Pakka: {len(self.stock)}", True, (180, 225, 190)
      )
      surface.blit(cnt, (40, 602))

    draw_btn = pygame.Rect(118, 520, 56, 40)
    can_draw = bool(self.stock) or (bool(self.waste) and self.recycles_left > 0)
    if can_draw:
      btn_col = (
          (50, 145, 80) if draw_btn.collidepoint(board_mouse) else (38, 115, 62)
      )
    else:
      btn_col = (30, 52, 38)
    pygame.draw.rect(surface, btn_col, draw_btn, border_radius=8)
    hl_draw = self.hint_data and self.hint_data["highlight_draw"]
    pygame.draw.rect(
        surface,
        HINT_HIGHLIGHT if hl_draw else (90, 175, 115),
        draw_btn,
        width=3 if hl_draw else 1,
        border_radius=8,
    )
    arrow_char = "→" if self.stock else ("↻" if self.recycles_left > 0 else "×")
    arrow = self.ui.font_ui.render(arrow_char, True, (255, 255, 255))
    surface.blit(arrow, arrow.get_rect(center=draw_btn.center))

    self.ui.draw_empty_slot(surface, 184, 495, w=self.card_w, h=self.card_h)
    if self.waste:
      top_w = self.waste[-1]
      is_sel = self.selected == ("waste", 0, 0)
      is_hov = top_w.rect.collidepoint(board_mouse)
      self.ui.draw_card(
          surface,
          top_w,
          184,
          495,
          is_hovered=is_hov,
          is_selected=is_sel,
          is_hint=(top_w in hint_cards),
          w=self.card_w,
          h=self.card_h,
      )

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
          f"PYRAMID ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  Siirrot: {self.moves}",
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