import sys
import pygame
from freecell import FreeCellGame
from klondike import KlondikeGame
from pyramid import PyramidGame
from settings import GameSettings, SettingsMenu
from spider import SpiderGame
from tripeaks import TriPeaksGame
from ui import BG_COLOR, BG_DARK, Button, UIRenderer

VIRTUAL_W = 980
VIRTUAL_H = 720


class SolitaireApp:

  def __init__(self):
    pygame.init()
    self.settings = GameSettings()
    self.screen = pygame.display.set_mode((VIRTUAL_W, VIRTUAL_H))
    pygame.display.set_caption(self.settings.translator.get("app_title"))

    self.virtual_surface = pygame.Surface((VIRTUAL_W, VIRTUAL_H))
    self.scale = 1.0
    self.offset_x = 0
    self.offset_y = 0

    self.clock = pygame.time.Clock()
    self.ui = UIRenderer(translator=self.settings.translator)
    self.current_view = None

    self.btn_klondike = Button(170, 235, 300, 58, "Klondike")
    self.btn_spider = Button(510, 235, 300, 58, "Spider")
    self.btn_freecell = Button(170, 315, 300, 58, "FreeCell")
    self.btn_tripeaks = Button(510, 315, 300, 58, "TriPeaks")
    self.btn_pyramid = Button(340, 395, 300, 58, "Pyramid")

    self.btn_settings = Button(
        340,
        490,
        300,
        52,
        "",
        bg=(28, 78, 158),
        hover_bg=(40, 100, 195),
    )
    self.btn_quit = Button(
        390, 565, 200, 46, "", bg=(175, 45, 45), hover_bg=(210, 60, 60)
    )

  def toggle_fullscreen(self):
    self.settings.fullscreen = not self.settings.fullscreen
    if self.settings.fullscreen:
      self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    else:
      self.screen = pygame.display.set_mode((VIRTUAL_W, VIRTUAL_H))
    self._update_viewport()

  def _update_viewport(self):
    win_w, win_h = self.screen.get_size()
    self.scale = min(win_w / VIRTUAL_W, win_h / VIRTUAL_H)
    scaled_w = int(VIRTUAL_W * self.scale)
    scaled_h = int(VIRTUAL_H * self.scale)
    self.offset_x = (win_w - scaled_w) // 2
    self.offset_y = (win_h - scaled_h) // 2

  def screen_to_virtual(self, pos):
    vx = int((pos[0] - self.offset_x) / self.scale)
    vy = int((pos[1] - self.offset_y) / self.scale)
    return (vx, vy)

  def _scale_event(self, event):
    if event.type in (
        pygame.MOUSEBUTTONDOWN,
        pygame.MOUSEBUTTONUP,
        pygame.MOUSEMOTION,
    ):
      data = dict(event.dict)
      data["pos"] = self.screen_to_virtual(event.pos)
      return pygame.event.Event(event.type, data)
    return event

  def return_to_menu(self):
    self.current_view = None

  def run(self):
    while True:
      orig_get_pos = pygame.mouse.get_pos
      virtual_mouse = self.screen_to_virtual(orig_get_pos())
      pygame.mouse.get_pos = lambda: virtual_mouse

      try:
        for raw_event in pygame.event.get():
          if raw_event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

          if raw_event.type == pygame.KEYDOWN:
            if raw_event.key == pygame.K_F11 or (
                raw_event.key == pygame.K_RETURN
                and (raw_event.mod & pygame.KMOD_ALT)
            ):
              self.toggle_fullscreen()
              continue

          event = self._scale_event(raw_event)

          if self.current_view:
            self.current_view.handle_event(event)
          else:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
              pos = event.pos
              if self.btn_klondike.is_clicked(pos):
                self.current_view = KlondikeGame(
                    self.ui, self.settings, self.return_to_menu
                )
              elif self.btn_spider.is_clicked(pos):
                self.current_view = SpiderGame(
                    self.ui, self.settings, self.return_to_menu
                )
              elif self.btn_freecell.is_clicked(pos):
                self.current_view = FreeCellGame(
                    self.ui, self.settings, self.return_to_menu
                )
              elif self.btn_tripeaks.is_clicked(pos):
                self.current_view = TriPeaksGame(
                    self.ui, self.settings, self.return_to_menu
                )
              elif self.btn_pyramid.is_clicked(pos):
                self.current_view = PyramidGame(
                    self.ui, self.settings, self.return_to_menu
                )
              elif self.btn_settings.is_clicked(pos):
                self.current_view = SettingsMenu(
                    self.ui,
                    self.settings,
                    self.return_to_menu,
                    self.toggle_fullscreen,
                )
              elif self.btn_quit.is_clicked(pos):
                pygame.quit()
                sys.exit()

        self.virtual_surface.fill(BG_COLOR)

        if self.current_view:
          if isinstance(self.current_view, SettingsMenu):
            self.current_view.draw(self.virtual_surface, virtual_mouse)
          else:
            self.current_view.draw(self.virtual_surface)
        else:
          t = self.settings.translator.get
          title = self.ui.font_title.render(
              t("app_title_upper"), True, (255, 255, 255)
          )
          diff_name = self.settings.difficulty_label()
          sub = self.ui.font_sub.render(
              t("subtitle_main", diff=diff_name),
              True,
              (165, 215, 175),
          )
          self.virtual_surface.blit(title, title.get_rect(center=(490, 125)))
          self.virtual_surface.blit(sub, sub.get_rect(center=(490, 170)))

          self.btn_settings.text = t("settings")
          self.btn_quit.text = t("quit")

          self.btn_klondike.draw(
              self.virtual_surface, self.ui.font_ui, virtual_mouse
          )
          self.btn_spider.draw(
              self.virtual_surface, self.ui.font_ui, virtual_mouse
          )
          self.btn_freecell.draw(
              self.virtual_surface, self.ui.font_ui, virtual_mouse
          )
          self.btn_tripeaks.draw(
              self.virtual_surface, self.ui.font_ui, virtual_mouse
          )
          self.btn_pyramid.draw(
              self.virtual_surface, self.ui.font_ui, virtual_mouse
          )
          self.btn_settings.draw(
              self.virtual_surface, self.ui.font_ui, virtual_mouse
          )
          self.btn_quit.draw(
              self.virtual_surface, self.ui.font_ui, virtual_mouse
          )
      finally:
        pygame.mouse.get_pos = orig_get_pos

      if self.settings.fullscreen:
        self.screen.fill(BG_DARK)
        scaled_w = int(VIRTUAL_W * self.scale)
        scaled_h = int(VIRTUAL_H * self.scale)
        scaled_surf = pygame.transform.smoothscale(
            self.virtual_surface, (scaled_w, scaled_h)
        )
        self.screen.blit(scaled_surf, (self.offset_x, self.offset_y))
      else:
        self.screen.blit(self.virtual_surface, (0, 0))

      pygame.display.flip()
      self.clock.tick(60)


if __name__ == "__main__":
  app = SolitaireApp()
  app.run()