# Flight

# ================================================================================================ #
# Imports

from enum import IntEnum, auto
from sys import exit
from time import time

import pygame as pg

from modules import *

# ================================================================================================ #
# Constants

WINDOW_WIDTH = 1920 // 2
WINDOW_HEIGHT = 1080 // 2

# ================================================================================================ #
# Acceleration

class Acceleration(pg.math.Vector2):
	def __init__(self, x: float, y: float):
		super().__init__(x, y)

# ================================================================================================ #
# Camera

class Camera(pg.math.Vector2):
	def __init__(self):
		super().__init__(0, 0)

# ================================================================================================ #
# DeltaTime

class DeltaTime:
	def __init__(self):
		self._last_time: float = time()
		self._value: float = 0.0

	@property
	def value(self) -> float:
		return self._value

	def update(self):
		now = time()
		self._value = now - self._last_time
		self._last_time = now

# ================================================================================================ #
# Game State

class GameState(IntEnum):
	QUIT	= auto()
	RUN		= auto()
	START	= auto()

# ================================================================================================ #
# Position

class Position(pg.math.Vector2):
	def __init__(self, x: float, y: float):
		super().__init__(x, y)

# ================================================================================================ #
# Ship

class Ship: pass

# ================================================================================================ #
# Velocity

class Velocity(pg.math.Vector2):
	def __init__(self, x: float, y: float):
		super().__init__(x, y)

# ================================================================================================ #
# Window

class Window:
	def __init__(self):
		self.surf = pg.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
		self.rect = self.surf.get_frect()

		pg.display.set_caption('Flight')

# ================================================================================================ #

def check_ship_collision(ecs: EntityComponentSystem):
	ships = ecs.query(Ship, Position)
	window = ecs.get_resource(Window)

	for entity, _, pos in ships:
		if window.rect.collidepoint(pos.xy): continue

		ecs.destroy_entity(entity)
		spawn_ship(ecs)

# ================================================================================================ #

def display(ecs: EntityComponentSystem):
	window = ecs.get_resource(Window)
	window.surf.fill((31, 31, 31))

	draw_ships(ecs)

	pg.display.flip()

# ================================================================================================ #

def draw_ships(ecs: EntityComponentSystem):
	camera = ecs.get_resource(Camera)
	window = ecs.get_resource(Window)
	ships = ecs.query(Ship, Position)

	for _, _, pos in ships:
		center = pos.xy - camera.xy
		pg.draw.circle(window.surf, (255, 255, 255), center, 10)

# ================================================================================================ #

def move_ships(ecs: EntityComponentSystem):
	dt = ecs.get_resource(DeltaTime).value
	ships = ecs.query(Ship, Position, Velocity, Acceleration)
	for _, _, pos, vel, acc in ships:
		vel += acc * dt
		pos += vel * dt

# ================================================================================================ #

def spawn_ship(ecs: EntityComponentSystem):
	ecs.create_entity_with(
		Ship(),
		Position(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2),
		Velocity(0, 0),
		Acceleration(1, 1)
	)

# ================================================================================================ #

def update_delta_time(ecs: EntityComponentSystem):
	ecs.get_resource(DeltaTime).update()

# ================================================================================================ #

def user_input(ecs: EntityComponentSystem):
	for event in pg.event.get():
		if event.type == pg.QUIT:
			ecs.set_resource(GameState.QUIT)

# ================================================================================================ #

class Flight:
	def __init__(self):
		pg.init()

		self.ecs: EntityComponentSystem = EntityComponentSystem()

		self.set_resources()
		self.add_systems()

	def set_resources(self):
		self.ecs.set_resource(Camera())
		self.ecs.set_resource(DeltaTime())
		self.ecs.set_resource(GameState.START)
		self.ecs.set_resource(Window())

	def add_systems(self):
		self.ecs.add_systems(
			Stage.STARTUP,
			spawn_ship
		)

		self.ecs.add_systems(
			Stage.PRE_UPDATE,
			update_delta_time,
			user_input
		)

		self.ecs.add_systems(
			Stage.UPDATE,
			check_ship_collision,
			move_ships
		)

		self.ecs.add_systems(
			Stage.RENDER,
			display
		)

	def run(self):
		self.ecs.set_resource(GameState.RUN)
		while self.ecs.get_resource(GameState) == GameState.RUN:
			self.ecs.update()
		pg.quit()
		exit()

# ================================================================================================ #

if __name__ == '__main__':
	flight = Flight()
	flight.run()