import pygame
from ui import BG_COLOR, Button

DIFFICULTY_LABELS = {
    "easy": "Helppo (Läpäistävä)",
    "normal": "Normaali (Läpäistävä)",
    "hard": "Vaikea (Satunnainen)",
}

DIFFICULTY_SHORT = {
    "easy": "Helppo",
    "normal": "Normaali",
    "hard": "Vaikea",
}


class GameSettings:

  def __init__(self):
    self.klondike_draw_count = 3
    self.fullscreen = False
    self.difficulty = "normal"  # "easy", "normal", "hard"


class SettingsMenu:

  def __init__(self, renderer, settings, back_callback, toggle_fullscreen_cb):
    self.ui = renderer
    self.settings = settings
    self.back_callback = back_callback
    self.toggle_fullscreen_cb = toggle_fullscreen_cb

    self.btn_back = Button(390, 610, 200, 50, "Tallenna ja palaa")

    self.diff_buttons = {
        "easy": Button(140, 210, 220, 54, "Helppo (Läpäistävä)"),
        "normal": Button(380, 210, 220, 54, "Normaali (Läpäistävä)"),
        "hard": Button(620, 210, 220, 54, "Vaikea (Satunnainen)"),
    }

    self.draw_buttons = {
        1: Button(310, 355, 100, 52, "1 kortti"),
        2: Button(440, 355, 100, 52, "2 korttia"),
        3: Button(570, 355, 100, 52, "3 korttia"),
    }
    self.btn_fullscreen = Button(340, 495, 300, 52, "")

  def handle_event(self, event):
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
      pos = event.pos
      if self.btn_back.is_clicked(pos):
        self.back_callback()
        return

      if self.btn_fullscreen.is_clicked(pos):
        self.toggle_fullscreen_cb()
        return

      for diff_key, btn in self.diff_buttons.items():
        if btn.is_clicked(pos):
          self.settings.difficulty = diff_key
          return

      for count, btn in self.draw_buttons.items():
        if btn.is_clicked(pos):
          self.settings.klondike_draw_count = count
          return

  def draw(self, surface, mouse_pos=(0, 0)):
    surface.fill(BG_COLOR)

    title = self.ui.font_title.render("PELIASETUKSET", True, (255, 255, 255))
    surface.blit(title, title.get_rect(center=(490, 85)))

    # 1. Vaikeustaso
    lbl_diff = self.ui.font_ui.render(
        "Vaikeustaso (Helppo ja Normaali takaavat läpäistävän pelin):",
        True,
        (210, 240, 220),
    )
    surface.blit(lbl_diff, lbl_diff.get_rect(center=(490, 170)))

    for diff_key, btn in self.diff_buttons.items():
      if self.settings.difficulty == diff_key:
        btn.bg = (210, 155, 25)
        btn.hover_bg = (230, 175, 40)
      else:
        btn.bg = (38, 115, 62)
        btn.hover_bg = (50, 145, 80)
      btn.draw(surface, self.ui.font_ui, mouse_pos)

    # 2. Klondike-nostoasetus
    lbl = self.ui.font_ui.render(
        "Klondike: Montako korttia nostetaan pakasta kerralla?",
        True,
        (210, 240, 220),
    )
    surface.blit(lbl, lbl.get_rect(center=(490, 315)))

    for count, btn in self.draw_buttons.items():
      if self.settings.klondike_draw_count == count:
        btn.bg = (210, 155, 25)
        btn.hover_bg = (230, 175, 40)
      else:
        btn.bg = (38, 115, 62)
        btn.hover_bg = (50, 145, 80)
      btn.draw(surface, self.ui.font_ui, mouse_pos)

    # 3. Näyttötila (Fullscreen)
    lbl_fs = self.ui.font_ui.render(
        "Näyttötila (pikanäppäin F11):",
        True,
        (210, 240, 220),
    )
    surface.blit(lbl_fs, lbl_fs.get_rect(center=(490, 455)))

    if self.settings.fullscreen:
      self.btn_fullscreen.text = "Koko näyttö: PÄÄLLÄ"
      self.btn_fullscreen.bg = (210, 155, 25)
      self.btn_fullscreen.hover_bg = (230, 175, 40)
    else:
      self.btn_fullscreen.text = "Koko näyttö: POIS"
      self.btn_fullscreen.bg = (38, 115, 62)
      self.btn_fullscreen.hover_bg = (50, 145, 80)
    self.btn_fullscreen.draw(surface, self.ui.font_ui, mouse_pos)

    self.btn_back.draw(surface, self.ui.font_ui, mouse_pos)