# Snake - Score

# ================================================================================================ #
# Imports

import pygame as pg

from .Color import *

# ================================================================================================ #
# Score Resource

class Score:
	def __init__(self):
		self.current: int = 0
		self.best: int = 0

		self.font = pg.font.Font(pg.font.get_default_font(), 50)

		self.update_surfaces()

	def update_surfaces(self):
		self.current_surf = self.font.render(str(self.current), True, Color.CURRENT_SCORE)
		self.current_rect = self.current_surf.get_frect()

		self.best_surf = self.font.render(str(self.best), True, Color.BEST_SCORE)
		self.best_rect = self.best_surf.get_frect()

	def increment(self):
		self.current += 1
		self.best = max(self.best, self.current)
		self.update_surfaces()

# ================================================================================================ #