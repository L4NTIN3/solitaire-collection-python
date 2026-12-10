import pygame
from localization import DEFAULT_LANG, LANGUAGES, Translator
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
    self.language = DEFAULT_LANG
    self.translator = Translator(self.language)

  def set_language(self, lang_code):
    self.language = lang_code
    self.translator.set_language(lang_code)

  def difficulty_label(self):
    key_map = {
        "easy": "diff_easy_long",
        "normal": "diff_normal_long",
        "hard": "diff_hard_long",
    }
    return self.translator.get(key_map.get(self.difficulty, self.difficulty))

  def difficulty_short(self):
    return self.translator.get(self.difficulty)


class SettingsMenu:

  def __init__(self, renderer, settings, back_callback, toggle_fullscreen_cb):
    self.ui = renderer
    self.settings = settings
    self.back_callback = back_callback
    self.toggle_fullscreen_cb = toggle_fullscreen_cb

    self.btn_back = Button(390, 648, 220, 48, "")

    self.diff_buttons = {
        "easy": Button(140, 155, 220, 48, ""),
        "normal": Button(380, 155, 220, 48, ""),
        "hard": Button(620, 155, 220, 48, ""),
    }

    self.draw_buttons = {
        1: Button(310, 275, 105, 46, ""),
        2: Button(440, 275, 105, 46, ""),
        3: Button(570, 275, 105, 46, ""),
    }
    self.btn_fullscreen = Button(340, 392, 300, 46, "")

    # Kielivalintapainikkeet (4 sarakkeessa)
    self.lang_buttons = {}
    cols = 4
    btn_w = 190
    btn_h = 38
    gap_x = 14
    total_w = cols * btn_w + (cols - 1) * gap_x
    start_x = (980 - total_w) // 2

    for idx, (code, _) in enumerate(LANGUAGES):
      r = idx // cols
      c = idx % cols
      bx = start_x + c * (btn_w + gap_x)
      by = 505 + r * 46
      label = self.settings.translator.language_name(code)
      self.lang_buttons[code] = Button(bx, by, btn_w, btn_h, label)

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

      for lang_code, btn in self.lang_buttons.items():
        if btn.is_clicked(pos):
          self.settings.set_language(lang_code)
          pygame.display.set_caption(self.settings.translator.get("app_title"))
          return

  def draw(self, surface, mouse_pos=(0, 0)):
    t = self.settings.translator.get
    surface.fill(BG_COLOR)

    title = self.ui.font_title.render(
        t("settings_title"), True, (255, 255, 255)
    )
    surface.blit(title, title.get_rect(center=(490, 58)))

    # 1. Vaikeustaso
    lbl_diff = self.ui.font_ui.render(
        t("diff_header"),
        True,
        (210, 240, 220),
    )
    surface.blit(lbl_diff, lbl_diff.get_rect(center=(490, 122)))

    diff_keys = {
        "easy": "diff_easy_long",
        "normal": "diff_normal_long",
        "hard": "diff_hard_long",
    }
    for diff_key, btn in self.diff_buttons.items():
      btn.text = t(diff_keys[diff_key])
      if self.settings.difficulty == diff_key:
        btn.bg = (210, 155, 25)
        btn.hover_bg = (230, 175, 40)
      else:
        btn.bg = (38, 115, 62)
        btn.hover_bg = (50, 145, 80)
      btn.draw(surface, self.ui.font_sub, mouse_pos)

    # 2. Klondike-nostoasetus
    lbl = self.ui.font_ui.render(
        t("klondike_draw_header"),
        True,
        (210, 240, 220),
    )
    surface.blit(lbl, lbl.get_rect(center=(490, 244)))

    for count, btn in self.draw_buttons.items():
      btn.text = t("one_card") if count == 1 else t("n_cards", n=count)
      if self.settings.klondike_draw_count == count:
        btn.bg = (210, 155, 25)
        btn.hover_bg = (230, 175, 40)
      else:
        btn.bg = (38, 115, 62)
        btn.hover_bg = (50, 145, 80)
      btn.draw(surface, self.ui.font_sub, mouse_pos)

    # 3. Näyttötila (Fullscreen)
    lbl_fs = self.ui.font_ui.render(
        t("display_header"),
        True,
        (210, 240, 220),
    )
    surface.blit(lbl_fs, lbl_fs.get_rect(center=(490, 362)))

    if self.settings.fullscreen:
      self.btn_fullscreen.text = t("fullscreen_on")
      self.btn_fullscreen.bg = (210, 155, 25)
      self.btn_fullscreen.hover_bg = (230, 175, 40)
    else:
      self.btn_fullscreen.text = t("fullscreen_off")
      self.btn_fullscreen.bg = (38, 115, 62)
      self.btn_fullscreen.hover_bg = (50, 145, 80)
    self.btn_fullscreen.draw(surface, self.ui.font_sub, mouse_pos)

    # 4. Kieli
    lbl_lang = self.ui.font_ui.render(
        f"{t('language')}:",
        True,
        (210, 240, 220),
    )
    surface.blit(lbl_lang, lbl_lang.get_rect(center=(490, 474)))

    for lang_code, btn in self.lang_buttons.items():
      if self.settings.language == lang_code:
        btn.bg = (210, 155, 25)
        btn.hover_bg = (230, 175, 40)
      else:
        btn.bg = (38, 115, 62)
        btn.hover_bg = (50, 145, 80)
      btn.draw(surface, self.ui.font_sub, mouse_pos)

    self.btn_back.text = t("save_and_back")
    self.btn_back.draw(surface, self.ui.font_ui, mouse_pos)