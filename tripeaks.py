import copy
import pygame
from settings import DIFFICULTY_SHORT
from solvable import generate_tripeaks_deal
from ui import BG_DARK, Button, Card, HINT_HIGHLIGHT


class TriPeaksGame:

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
    self.card_w = 72
    self.card_h = 104
    self.end_buttons = (None, None, None)
    self.new_game()

  def _build_layout_from_deck(self, deck):
    nodes = []
    step_x = 84
    start_x_base = 85

    for c in [1.5, 4.5, 7.5]:
      nodes.append({
          "x": start_x_base + c * step_x,
          "y": 40,
          "card": deck.pop(),
          "children": [],
      })

    for i, c in enumerate([1, 2, 4, 5, 7, 8]):
      idx = len(nodes)
      nodes.append({
          "x": start_x_base + c * step_x,
          "y": 100,
          "card": deck.pop(),
          "children": [],
      })
      nodes[i // 2]["children"].append(idx)

    for i, c in enumerate([0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5]):
      idx = len(nodes)
      nodes.append({
          "x": start_x_base + c * step_x,
          "y": 160,
          "card": deck.pop(),
          "children": [],
      })
      peak = i // 3
      pos_in_peak = i % 3
      r1_base = 3 + peak * 2
      if pos_in_peak in (0, 1):
        nodes[r1_base]["children"].append(idx)
      if pos_in_peak in (1, 2):
        nodes[r1_base + 1]["children"].append(idx)

    for i in range(10):
      idx = len(nodes)
      nodes.append({
          "x": start_x_base + i * step_x,
          "y": 220,
          "card": deck.pop(),
          "children": [],
      })
      r2_start = 9
      if i > 0:
        nodes[r2_start + i - 1]["children"].append(idx)
      if i < 9:
        nodes[r2_start + i]["children"].append(idx)

    first_waste = deck.pop()
    first_waste.face_up = True
    return nodes, [first_waste], deck

  def new_game(self):
    self.ui.victory_cascade.stop()
    self.moves = 0
    self.streak = 0
    self.score = 100
    self.start_ticks = pygame.time.get_ticks()
    self.elapsed_seconds = 0
    self.won = False
    self.game_over = False
    self.history = []
    self.hint_data = None

    self.nodes, self.waste, self.stock = generate_tripeaks_deal(
        self.settings.difficulty, self._build_layout_from_deck
    )
    self.update_exposed_cards()
    self.check_end_state()

  def _add_score(self, delta):
    self.score = max(0, self.score + delta)

  def clear_hint(self):
    self.hint_data = None

  def find_available_move(self):
    for node in reversed(self.nodes):
      card = node["card"]
      if card and self.is_node_free(node) and self.can_play_card(card):
        return {
            "cards": [card],
            "highlight_stock": False,
            "text": f"Vihje: Pelaa {card}",
        }
    if self.stock:
      return {
          "cards": [],
          "highlight_stock": True,
          "text": "Vihje: Nosta kortti pakasta",
      }
    return None

  def trigger_hint(self):
    if self.won or self.game_over:
      return
    self.hint_data = self.find_available_move()
    if self.hint_data is None:
      self.game_over = True
    else:
      self._add_score(-2)

  def update_exposed_cards(self):
    for node in self.nodes:
      if node["card"] is None:
        continue
      is_free = all(
          self.nodes[ch]["card"] is None for ch in node["children"]
      )
      if is_free:
        node["card"].face_up = True

  def is_node_free(self, node):
    if node["card"] is None:
      return False
    return all(self.nodes[ch]["card"] is None for ch in node["children"])

  def can_play_card(self, card):
    top = self.waste[-1]
    diff = abs(card.rank - top.rank)
    return diff == 1 or diff == 12

  def save_state(self):
    self.history.append((
        copy.deepcopy(self.nodes),
        copy.deepcopy(self.stock),
        copy.deepcopy(self.waste),
        self.moves,
        self.streak,
        self.score,
    ))

  def undo(self):
    if not self.history:
      return
    (
        self.nodes,
        self.stock,
        self.waste,
        self.moves,
        self.streak,
        prev_score,
    ) = self.history.pop()
    self.score = max(0, prev_score - 15)
    self.won = False
    self.game_over = False
    self.clear_hint()

  def check_end_state(self):
    if all(n["card"] is None for n in self.nodes):
      if not self.won:
        time_bonus = max(0, 300 - self.elapsed_seconds)
        stock_bonus = len(self.stock) * 15
        self._add_score(time_bonus + stock_bonus)
      self.won = True
      return
    if self.find_available_move() is None:
      self.game_over = True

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

      stock_rect = pygame.Rect(370, 480, self.card_w, self.card_h)
      if stock_rect.collidepoint(pos) and self.stock:
        self.save_state()
        self.clear_hint()
        c = self.stock.pop()
        c.face_up = True
        self.waste.append(c)
        self.moves += 1
        self.streak = 0
        self._add_score(-5)
        self.check_end_state()
        return

      for idx, node in reversed(list(enumerate(self.nodes))):
        card = node["card"]
        if (
            card
            and self.is_node_free(node)
            and card.rect.collidepoint(pos)
            and self.can_play_card(card)
        ):
          self.save_state()
          self.clear_hint()
          node["card"] = None
          self.waste.append(card)
          self.moves += 1
          self.streak += 1
          peak_bonus = 50 if idx in (0, 1, 2) else 0
          self._add_score(10 * self.streak + peak_bonus)
          self.update_exposed_cards()
          self.check_end_state()
          return

  def draw(self, surface):
    if not (self.won or self.game_over):
      self.elapsed_seconds = (pygame.time.get_ticks() - self.start_ticks) // 1000

    real_mouse = pygame.mouse.get_pos()
    board_mouse = (-100, -100) if (self.won or self.game_over) else real_mouse
    hint_cards = self.hint_data["cards"] if self.hint_data else []

    for node in self.nodes:
      card = node["card"]
      if card is None:
        continue
      free = self.is_node_free(node)
      playable = free and self.can_play_card(card)
      is_hov = playable and card.rect.collidepoint(board_mouse)
      self.ui.draw_card(
          surface,
          card,
          int(node["x"]),
          int(node["y"]),
          is_hovered=is_hov,
          is_hint=(card in hint_cards),
          w=self.card_w,
          h=self.card_h,
      )

    stock_hint = self.hint_data and self.hint_data["highlight_stock"]
    if self.stock:
      self.ui.draw_card(
          surface,
          Card("♠", 1, False),
          370,
          480,
          is_hovered=pygame.Rect(
              370, 480, self.card_w, self.card_h
          ).collidepoint(board_mouse),
          is_hint=bool(stock_hint),
          w=self.card_w,
          h=self.card_h,
      )
      cnt = self.ui.font_ui.render(str(len(self.stock)), True, (255, 255, 255))
      surface.blit(
          cnt,
          cnt.get_rect(center=(370 + self.card_w // 2, 480 + self.card_h // 2)),
      )
    else:
      self.ui.draw_empty_slot(
          surface, 370, 480, "Tyhjä", w=self.card_w, h=self.card_h
      )

    if self.waste:
      self.ui.draw_card(
          surface, self.waste[-1], 510, 480, w=self.card_w, h=self.card_h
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
          f"TRIPEAKS ({diff_lbl})  |  ⏱ {time_str}  |  ★ {self.score} p  |  Putki: {self.streak}",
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