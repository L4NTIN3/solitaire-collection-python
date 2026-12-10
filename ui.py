import math
import random
import pygame

# Vakiot korttien ja pelipöydän mittoihin
CARD_W = 86
CARD_H = 124

# Korttipakan vakiot
SUITS = ["♠", "♥", "♦", "♣"]
RANKS = list(range(1, 14))
SUIT_SYMBOLS = {
    "♠": "♠",
    "♥": "♥",
    "♦": "♦",
    "♣": "♣",
}
SUIT_COLORS = {
    "♠": "black",
    "♣": "black",
    "♥": "red",
    "♦": "red",
}
RANK_NAMES = {
    1: "A",
    2: "2",
    3: "3",
    4: "4",
    5: "5",
    6: "6",
    7: "7",
    8: "8",
    9: "9",
    10: "10",
    11: "J",
    12: "Q",
    13: "K",
}

# Klassiset symboliasettelut numerokorteille (2-10)
PIP_LAYOUTS = {
    2: [(0.5, 0.16), (0.5, 0.84)],
    3: [(0.5, 0.16), (0.5, 0.50), (0.5, 0.84)],
    4: [(0.28, 0.16), (0.72, 0.16), (0.28, 0.84), (0.72, 0.84)],
    5: [
        (0.28, 0.16),
        (0.72, 0.16),
        (0.50, 0.50),
        (0.28, 0.84),
        (0.72, 0.84),
    ],
    6: [
        (0.28, 0.16),
        (0.72, 0.16),
        (0.28, 0.50),
        (0.72, 0.50),
        (0.28, 0.84),
        (0.72, 0.84),
    ],
    7: [
        (0.28, 0.16),
        (0.72, 0.16),
        (0.50, 0.33),
        (0.28, 0.50),
        (0.72, 0.50),
        (0.28, 0.84),
        (0.72, 0.84),
    ],
    8: [
        (0.28, 0.16),
        (0.72, 0.16),
        (0.50, 0.33),
        (0.28, 0.50),
        (0.72, 0.50),
        (0.50, 0.67),
        (0.28, 0.84),
        (0.72, 0.84),
    ],
    9: [
        (0.28, 0.14),
        (0.72, 0.14),
        (0.28, 0.38),
        (0.72, 0.38),
        (0.50, 0.50),
        (0.28, 0.62),
        (0.72, 0.62),
        (0.28, 0.86),
        (0.72, 0.86),
    ],
    10: [
        (0.28, 0.14),
        (0.72, 0.14),
        (0.50, 0.26),
        (0.28, 0.38),
        (0.72, 0.38),
        (0.28, 0.62),
        (0.72, 0.62),
        (0.50, 0.74),
        (0.28, 0.86),
        (0.72, 0.86),
    ],
}

# Väripaletti
BG_COLOR = (16, 72, 38)
BG_FELT = (16, 72, 38)
BG_DARK = (10, 44, 24)
CARD_BACK = (26, 68, 138)
GOLD_ROYAL = (230, 185, 55)
GOLD = (230, 185, 55)
WHITE = (255, 255, 255)
BLACK = (24, 28, 34)
RED = (210, 32, 38)
HINT_HIGHLIGHT = (85, 235, 135)
SELECT_HIGHLIGHT = (255, 215, 65)
HOVER_HIGHLIGHT = (140, 215, 255)


class Card:

  def __init__(self, suit, rank, face_up=False):
    self.suit = suit
    self.rank = rank
    self.face_up = face_up
    self.rect = pygame.Rect(0, 0, CARD_W, CARD_H)

  @property
  def color(self):
    return "red" if self.suit in ("♥", "♦") else "black"

  @property
  def rank_str(self):
    return RANK_NAMES.get(self.rank, str(self.rank))

  def __repr__(self):
    return f"{self.suit}{self.rank_str}"


class VictoryCascade:
  """Hallitsee klassista Windows-pasianssin hyppivien korttien voittoanimaatiota."""

  def __init__(self, renderer, width=980, height=720):
    self.renderer = renderer
    self.width = width
    self.height = height
    self.trail_surface = pygame.Surface((width, height), pygame.SRCALPHA)
    self.active = False
    self.deck_queue = []
    self.active_cards = []
    self.spawn_timer = 0

  def start(self):
    self.trail_surface.fill((0, 0, 0, 0))
    self.active = True
    self.active_cards = []
    self.spawn_timer = 0

    self.deck_queue = []
    for rank in range(13, 0, -1):
      for suit in SUITS:
        self.deck_queue.append(Card(suit, rank, face_up=True))

  def stop(self):
    self.active = False
    self.active_cards = []
    self.deck_queue = []

  def _spawn_next(self):
    if not self.deck_queue:
      return
    card = self.deck_queue.pop(0)
    slot_idx = len(self.deck_queue) % 4
    start_x = 465.0 + slot_idx * 115.0
    start_y = 28.0

    vx = random.choice([-1, 1]) * random.uniform(3.2, 6.8)
    vy = random.uniform(-4.5, -1.0)
    self.active_cards.append({
        "card": card,
        "x": start_x,
        "y": start_y,
        "vx": vx,
        "vy": vy,
    })

  def update_and_draw(self, target_surface):
    if not self.active:
      self.start()

    self.spawn_timer += 1
    if self.spawn_timer >= 14 and self.deck_queue:
      self.spawn_timer = 0
      self._spawn_next()
    elif not self.active_cards and not self.deck_queue:
      self.start()
      self._spawn_next()

    gravity = 0.55
    floor_y = self.height - CARD_H - 8

    for item in self.active_cards[:]:
      item["vy"] += gravity
      item["x"] += item["vx"]
      item["y"] += item["vy"]

      if item["y"] >= floor_y:
        item["y"] = floor_y
        item["vy"] = -abs(item["vy"]) * random.uniform(0.76, 0.86)
        if abs(item["vy"]) < 2.2:
          item["vy"] = -4.0

      self.renderer.draw_card(
          self.trail_surface,
          item["card"],
          int(item["x"]),
          int(item["y"]),
      )

      if item["x"] < -CARD_W - 20 or item["x"] > self.width + 20:
        self.active_cards.remove(item)

    target_surface.blit(self.trail_surface, (0, 0))


class UIRenderer:

  def __init__(self):
    self.font_title = self._load_font(36, bold=True)
    self.font_ui = self._load_font(20, bold=True)
    self.font_sub = self._load_font(16, bold=False)
    self.font_card_corner = self._load_font(17, bold=True)
    self.font_card_center = self._load_font(34, bold=True)
    self.font_pip_std = self._load_font(18, bold=True)
    self.font_pip_small = self._load_font(14, bold=True)
    self.font_ace_big = self._load_font(56, bold=True)
    self.font_ace_small = self._load_font(44, bold=True)
    self.font_court_suit = self._load_font(22, bold=True)
    self.font_court_suit_sm = self._load_font(17, bold=True)
    self.victory_cascade = VictoryCascade(self)

  def _load_font(self, size, bold=False):
    candidates = [
        "DejaVu Sans",
        "Arial Unicode MS",
        "Apple Symbols",
        "Segoe UI Symbol",
        "Helvetica",
        "Arial",
    ]
    for name in candidates:
      path = pygame.font.match_font(name, bold=bold)
      if path:
        return pygame.font.Font(path, size)
    return pygame.font.SysFont(None, size, bold=bold)

  def format_time(self, seconds):
    mins = int(seconds) // 60
    secs = int(seconds) % 60
    return f"{mins:02d}:{secs:02d}"

  def draw_empty_slot(
      self, surface, x, y, label="", is_hint=False, w=CARD_W, h=CARD_H
  ):
    rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(surface, (12, 56, 30), rect, border_radius=9)
    border_col = HINT_HIGHLIGHT if is_hint else (45, 118, 72)
    border_w = 3 if is_hint else 2
    pygame.draw.rect(surface, border_col, rect, width=border_w, border_radius=9)

    if label:
      txt = self.font_ui.render(label, True, (75, 150, 102))
      surface.blit(txt, txt.get_rect(center=rect.center))

  def _draw_pip_artwork(self, surface, card, rect, txt_col):
    """Piirtää numerokorttien (2-10) maasymbolit klassisen asettelun mukaisesti."""
    coords = PIP_LAYOUTS.get(card.rank)
    if not coords:
      return

    is_small = rect.width < 75
    pip_font = self.font_pip_small if is_small else self.font_pip_std

    pad_x = 13 if is_small else 16
    pad_y = 10 if is_small else 12
    area_x = rect.x + pad_x
    area_y = rect.y + pad_y
    area_w = rect.width - pad_x * 2
    area_h = rect.height - pad_y * 2

    pip_up = pip_font.render(card.suit, True, txt_col)
    pip_down = pygame.transform.rotate(pip_up, 180)

    for rx, ry in coords:
      px = int(area_x + rx * area_w)
      py = int(area_y + ry * area_h)
      surf = pip_down if ry > 0.55 else pip_up
      surface.blit(surf, surf.get_rect(center=(px, py)))

  def _draw_ace_artwork(self, surface, card, rect, txt_col):
    """Piirtää klassisen suuren keskussymbolin ässille ja kultakoristeet pataässälle."""
    cx, cy = rect.centerx, rect.centery + 2
    is_small = rect.width < 75
    ace_font = self.font_ace_small if is_small else self.font_ace_big

    if card.suit == "♠":
      # Pataässän kultainen varjostus ja koristeviivat ylä- ja alapuolella
      gold_surf = ace_font.render(card.suit, True, GOLD_ROYAL)
      surface.blit(gold_surf, gold_surf.get_rect(center=(cx + 2, cy + 2)))
      line_w = 18 if is_small else 24
      offset_y = 24 if is_small else 31
      pygame.draw.line(
          surface,
          GOLD_ROYAL,
          (cx - line_w, cy - offset_y),
          (cx + line_w, cy - offset_y),
          width=1,
      )
      pygame.draw.line(
          surface,
          GOLD_ROYAL,
          (cx - line_w, cy + offset_y),
          (cx + line_w, cy + offset_y),
          width=1,
      )

    c_surf = ace_font.render(card.suit, True, txt_col)
    surface.blit(c_surf, c_surf.get_rect(center=(cx, cy)))

  def _draw_court_figure(self, surface, rank, cx, cy, is_small, primary_col, gold_col):
    """Piirtää symmetrisen, klassisen pelikorttihahmon (J, Q, K) kehyksen keskelle."""
    scale = 0.78 if is_small else 1.0
    s = lambda v: int(round(v * scale))

    # Pää / kasvokuvio keskellä
    head_r = s(7)
    pygame.draw.circle(surface, (252, 232, 206), (cx, cy - s(4)), head_r)
    pygame.draw.circle(surface, (90, 75, 60), (cx, cy - s(4)), head_r, width=1)

    # Kuninkaallinen viitta / hartiat
    robe_pts = [
        (cx - s(16), cy + s(22)),
        (cx - s(12), cy + s(5)),
        (cx + s(12), cy + s(5)),
        (cx + s(16), cy + s(22)),
    ]
    pygame.draw.polygon(surface, primary_col, robe_pts)
    pygame.draw.polygon(surface, gold_col, robe_pts, width=1)

    # Kultainen kaulus / rintakoriste
    pygame.draw.line(
        surface, gold_col, (cx - s(9), cy + s(6)), (cx + s(9), cy + s(6)), width=2
    )
    pygame.draw.line(
        surface, gold_col, (cx, cy + s(6)), (cx, cy + s(21)), width=2
    )

    if rank == 13:
      # KUNINGAS: Kolmikärkinen kultakruunu + miekka
      crown_pts = [
          (cx - s(9), cy - s(11)),
          (cx - s(10), cy - s(19)),
          (cx - s(4), cy - s(14)),
          (cx, cy - s(21)),
          (cx + s(4), cy - s(14)),
          (cx + s(10), cy - s(19)),
          (cx + s(9), cy - s(11)),
      ]
      pygame.draw.polygon(surface, gold_col, crown_pts)
      pygame.draw.polygon(surface, (110, 80, 15), crown_pts, width=1)
      # Parta
      pygame.draw.arc(
          surface,
          (80, 75, 70),
          pygame.Rect(cx - s(6), cy - s(5), s(12), s(10)),
          math.pi,
          2 * math.pi,
          width=2,
      )
    elif rank == 12:
      # KUNINGATAR: Siro tiara + ruusu kädessä
      tiara_pts = [
          (cx - s(8), cy - s(11)),
          (cx - s(5), cy - s(17)),
          (cx, cy - s(20)),
          (cx + s(5), cy - s(17)),
          (cx + s(8), cy - s(11)),
      ]
      pygame.draw.polygon(surface, gold_col, tiara_pts)
      pygame.draw.polygon(surface, (130, 95, 20), tiara_pts, width=1)
      # Ruusu rinnalla
      pygame.draw.circle(surface, (220, 45, 75), (cx + s(8), cy + s(12)), s(3))
    elif rank == 11:
      # JÄTKÄ: Paašin lakki sulalla + hilpari
      cap_pts = [
          (cx - s(9), cy - s(10)),
          (cx - s(7), cy - s(16)),
          (cx + s(7), cy - s(16)),
          (cx + s(9), cy - s(10)),
      ]
      pygame.draw.polygon(surface, primary_col, cap_pts)
      pygame.draw.line(
          surface, gold_col, (cx - s(9), cy - s(10)), (cx + s(9), cy - s(10)), width=2
      )
      # Sulka lakissa
      pygame.draw.line(
          surface, WHITE, (cx + s(5), cy - s(15)), (cx + s(11), cy - s(21)), width=2
      )

  def _draw_court_artwork(self, surface, card, rect, txt_col):
    """Piirtää klassisen pelikorttikehyksen, hahmon ja maasymbolit kuvakorteille."""
    is_small = rect.width < 75
    pad_x = 15 if is_small else 19
    pad_y = 13 if is_small else 17

    frame = pygame.Rect(
        rect.x + pad_x,
        rect.y + pad_y,
        rect.width - pad_x * 2,
        rect.height - pad_y * 2,
    )

    # Klassinen kerma-/sinisävyinen tausta ja tuplakehys
    bg_tint = (252, 245, 235) if card.color == "red" else (240, 245, 252)
    primary_col = (195, 34, 44) if card.color == "red" else (28, 64, 128)
    pygame.draw.rect(surface, bg_tint, frame, border_radius=4)
    pygame.draw.rect(surface, primary_col, frame, width=2, border_radius=4)
    inner_frame = frame.inflate(-4, -4)
    pygame.draw.rect(surface, GOLD_ROYAL, inner_frame, width=1, border_radius=3)

    # Keskihahmo
    self._draw_court_figure(
        surface,
        card.rank,
        frame.centerx,
        frame.centery + 2,
        is_small,
        primary_col,
        GOLD_ROYAL,
    )

    # Pienet maasymbolit kehyksen ylävasemmassa ja alaoikeassa kulmassa
    c_font = self.font_court_suit_sm if is_small else self.font_court_suit
    s_top = c_font.render(card.suit, True, txt_col)
    s_bot = pygame.transform.rotate(s_top, 180)
    margin = 4 if is_small else 5
    surface.blit(s_top, (frame.left + margin, frame.top + margin - 2))
    surface.blit(
        s_bot,
        (
            frame.right - s_bot.get_width() - margin,
            frame.bottom - s_bot.get_height() - margin + 2,
        ),
    )

  def draw_card(
      self,
      surface,
      card,
      x,
      y,
      is_hovered=False,
      is_selected=False,
      is_dragging=False,
      is_hint=False,
      w=CARD_W,
      h=CARD_H,
  ):
    rect = pygame.Rect(x, y, w, h)
    card.rect = rect

    # Varjo
    shadow_offset = 6 if is_dragging else 2
    shadow_rect = rect.move(shadow_offset, shadow_offset)
    pygame.draw.rect(surface, (8, 32, 18), shadow_rect, border_radius=9)

    if not card.face_up:
      pygame.draw.rect(surface, CARD_BACK, rect, border_radius=9)
      inner = rect.inflate(-10, -10)
      pygame.draw.rect(surface, (38, 92, 178), inner, border_radius=6)
      pygame.draw.rect(
          surface, (150, 185, 240), inner, width=1, border_radius=6
      )
      border_col = HINT_HIGHLIGHT if is_hint else (200, 218, 245)
      border_w = 3 if is_hint else 1
      pygame.draw.rect(surface, border_col, rect, width=border_w, border_radius=9)
      return

    bg_col = (255, 253, 246) if is_selected else (250, 250, 252)
    pygame.draw.rect(surface, bg_col, rect, border_radius=9)

    if is_selected:
      border_col = SELECT_HIGHLIGHT
      border_w = 3
    elif is_hint:
      border_col = HINT_HIGHLIGHT
      border_w = 3
    elif is_hovered or is_dragging:
      border_col = HOVER_HIGHLIGHT
      border_w = 3
    else:
      border_col = (180, 185, 192)
      border_w = 1

    pygame.draw.rect(surface, border_col, rect, width=border_w, border_radius=9)

    txt_col = RED if card.color == "red" else BLACK
    rank_s = card.rank_str
    suit_s = card.suit

    # Vasen yläkulma
    r_surf = self.font_card_corner.render(rank_s, True, txt_col)
    s_small = self.font_card_corner.render(suit_s, True, txt_col)
    surface.blit(r_surf, (x + 5, y + 4))
    surface.blit(s_small, (x + 5, y + 21))

    # Oikea alakulma
    r_bot = pygame.transform.rotate(r_surf, 180)
    s_bot = pygame.transform.rotate(s_small, 180)
    surface.blit(
        r_bot, (x + w - r_bot.get_width() - 5, y + h - r_bot.get_height() - 4)
    )
    surface.blit(
        s_bot, (x + w - s_bot.get_width() - 5, y + h - s_bot.get_height() - 21)
    )

    # Kortin keskiosan grafiikka arvon mukaan
    if card.rank == 1:
      self._draw_ace_artwork(surface, card, rect, txt_col)
    elif card.rank in (11, 12, 13):
      self._draw_court_artwork(surface, card, rect, txt_col)
    elif 2 <= card.rank <= 10:
      self._draw_pip_artwork(surface, card, rect, txt_col)
    else:
      c_surf = self.font_card_center.render(suit_s, True, txt_col)
      surface.blit(c_surf, c_surf.get_rect(center=(x + w // 2, y + h // 2 + 2)))

  def draw_end_overlay(
      self,
      surface,
      won,
      moves,
      elapsed_seconds,
      score,
      difficulty_label,
      mouse_pos,
      can_undo=False,
  ):
    """Piirtää tumman peittokalvon, voittoanimaation ja Voitto / Peli päättyi -kortin."""
    overlay = pygame.Surface((980, 720), pygame.SRCALPHA)
    overlay.fill((8, 22, 14, 175 if won else 195))
    surface.blit(overlay, (0, 0))

    if won:
      self.victory_cascade.update_and_draw(surface)
    elif self.victory_cascade.active:
      self.victory_cascade.stop()

    card_rect = pygame.Rect(220, 185, 540, 340)
    shadow_rect = card_rect.move(0, 8)
    pygame.draw.rect(surface, (5, 14, 9), shadow_rect, border_radius=18)
    pygame.draw.rect(surface, (18, 56, 32), card_rect, border_radius=18)

    border_col = GOLD_ROYAL if won else (215, 75, 75)
    pygame.draw.rect(surface, border_col, card_rect, width=3, border_radius=18)

    if won:
      title_txt = "VOITTO!"
      title_col = (255, 220, 70)
    else:
      title_txt = "PELI PÄÄTTYI"
      title_col = (255, 115, 115)

    t_surf = self.font_title.render(title_txt, True, title_col)
    surface.blit(t_surf, t_surf.get_rect(center=(490, 245)))

    time_str = self.format_time(elapsed_seconds)
    stats_1 = f"Taso: {difficulty_label}  •  Aika: {time_str}  •  Siirrot: {moves}"
    stats_2 = f"Loppupisteet: {score} p"

    s1_surf = self.font_sub.render(stats_1, True, (215, 238, 222))
    s2_surf = self.font_ui.render(stats_2, True, (255, 225, 110))
    surface.blit(s1_surf, s1_surf.get_rect(center=(490, 298)))
    surface.blit(s2_surf, s2_surf.get_rect(center=(490, 332)))

    pygame.draw.line(
        surface, (48, 105, 68), (265, 362), (715, 362), width=1
    )

    btn_new = Button(
        275, 385, 200, 52, "Uusi peli", bg=(35, 135, 75), hover_bg=(48, 170, 95)
    )
    btn_quit = Button(
        505, 385, 200, 52, "Lopeta", bg=(175, 48, 48), hover_bg=(210, 62, 62)
    )
    btn_new.draw(surface, self.font_ui, mouse_pos)
    btn_quit.draw(surface, self.font_ui, mouse_pos)

    btn_undo = None
    if not won and can_undo:
      btn_undo = Button(
          365,
          452,
          250,
          42,
          "↩ Peruuta edellinen siirto",
          bg=(165, 115, 25),
          hover_bg=(195, 140, 35),
      )
      btn_undo.draw(surface, self.font_sub, mouse_pos)

    return btn_new, btn_quit, btn_undo


class Button:

  def __init__(
      self,
      x,
      y,
      w,
      h,
      text,
      bg=(28, 92, 52),
      hover_bg=(40, 125, 72),
      text_color=(245, 250, 245),
  ):
    self.rect = pygame.Rect(x, y, w, h)
    self.text = text
    self.bg = bg
    self.hover_bg = hover_bg
    self.text_color = text_color
    self.enabled = True

  def is_clicked(self, pos):
    return self.enabled and self.rect.collidepoint(pos)

  def draw(self, surface, font, mouse_pos):
    if not self.enabled:
      col = (24, 48, 34)
      t_col = (110, 135, 120)
      border_col = (42, 75, 55)
    elif self.rect.collidepoint(mouse_pos):
      col = self.hover_bg
      t_col = self.text_color
      border_col = (140, 220, 165)
    else:
      col = self.bg
      t_col = self.text_color
      border_col = (70, 145, 95)

    pygame.draw.rect(surface, col, self.rect, border_radius=8)
    pygame.draw.rect(surface, border_col, self.rect, width=1, border_radius=8)

    lbl = font.render(self.text, True, t_col)
    surface.blit(lbl, lbl.get_rect(center=self.rect.center))