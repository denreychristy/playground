# Snake

# ================================================================================================ #
# Imports

from enum import auto, IntEnum
from random import randint
from sys import exit
from time import time

import pygame as pg

from modules import *

# ================================================================================================ #
# Constants

FPS = 5
GROUND_SIZE = 400
GRID_SIZE = 20
CELL_SIZE = GROUND_SIZE // GRID_SIZE

# ================================================================================================ #
# Flag Resource

class Flags:
	def __init__(self):
		self.direction_changed_this_frame: bool = False

def reset_direction_change_flag(ecs: EntityComponentSystem):
	flags = ecs.get_resource(Flags)
	flags.direction_changed_this_frame = False

# ================================================================================================ #
# Ground Resource

class Ground:
	def __init__(self):
		self._surf: pg.surface.Surface = pg.surface.Surface((GROUND_SIZE, GROUND_SIZE))
		self._surf.fill(Color.GROUND)
		self._rect: pg.rect.FRect = self._surf.get_frect()

	@property
	def rect(self) -> pg.rect.FRect:
		return self._rect

	@property
	def surf(self) -> pg.surface.Surface:
		return self._surf

# ================================================================================================ #
# Timer Component

class Timer:
	def __init__(self, interval_in_seconds: float):
		self._last_time: float = 0.0
		self._interval: float = interval_in_seconds

	def check(self) -> bool:
		now = time()

		if not (now - self._last_time) < self._interval:
			return False

		self._last_time = now
		return True

# ================================================================================================ #
# Window Resource

class Window:
	def __init__(self):
		self._surf: pg.surface.Surface = pg.display.set_mode((960, 540))
		self._rect: pg.rect.FRect = self._surf.get_frect()

		pg.display.set_caption('Snake')

	@property
	def rect(self) -> pg.rect.FRect:
		return self._rect

	@property
	def surf(self) -> pg.surface.Surface:
		return self._surf

# ================================================================================================ #
# Food Component

class Food:
	def __init__(self):
		pass

# ================================================================================================ #
# GridPosition Component

class GridPosition:
	def __init__(self, x: int, y: int):
		self.x: int = x
		self.y: int = y
	
	def __eq__(self, value: object) -> bool:
		if not isinstance(value, GridPosition): return False

		return self.x == value.x and self.y == value.y

	def __hash__(self) -> int:
		return hash((self.x, self.y))

	def __repr__(self) -> str:
		return f'GridPosition({self.x}, {self.y})'

# ================================================================================================ #
# SnakeBody Component

class SnakeBody:
	def __init__(self, age: int = 0):
		self.age: int = age

	def __repr__(self) -> str:
		return f'SnakeBody({str(self.age)})'

# ================================================================================================ #
# Game State Resource

class GameState(IntEnum):
	RUNNING = auto()

# ================================================================================================ #
# Startup System

def create_snake(ecs: EntityComponentSystem) -> None:
	ecs.create_entity_with(
		SnakeBody(0),
		GridPosition(GRID_SIZE // 2, GRID_SIZE // 2)
	)
	ecs.create_entity_with(
		SnakeBody(1),
		GridPosition((GRID_SIZE // 2) - 1, GRID_SIZE // 2)
	)
	ecs.create_entity_with(
		SnakeBody(2),
		GridPosition((GRID_SIZE // 2) - 2, GRID_SIZE // 2)
	)

def startup_system(ecs: EntityComponentSystem) -> None:
	# Align ground to window center
	window = ecs.get_resource(Window)
	ground = ecs.get_resource(Ground)
	ground.rect.center = window.rect.center

	create_snake(ecs)
	spawn_food(ecs)

# ================================================================================================ #
# Input System

def handle_quit(ecs: EntityComponentSystem, event: pg.event.Event) -> None:
	if event.type == pg.QUIT:
		pg.quit()
		exit()

def handle_wasd(ecs: EntityComponentSystem, event: pg.event.Event) -> None:
	if not event.type == pg.KEYDOWN: return

	flags = ecs.get_resource(Flags)
	if flags.direction_changed_this_frame: return

	current_direction = ecs.get_resource(Direction)

	if event.key in (pg.K_a, pg.K_LEFT) and current_direction != Direction.RIGHT:
		ecs.set_resource(Direction.LEFT)
		flags.direction_changed_this_frame = True
	elif event.key in (pg.K_w, pg.K_UP) and current_direction != Direction.DOWN:
		ecs.set_resource(Direction.UP)
		flags.direction_changed_this_frame = True
	elif event.key in (pg.K_d, pg.K_RIGHT) and current_direction != Direction.LEFT:
		ecs.set_resource(Direction.RIGHT)
		flags.direction_changed_this_frame = True
	elif event.key in (pg.K_s, pg.K_DOWN) and current_direction != Direction.UP:
		ecs.set_resource(Direction.DOWN)
		flags.direction_changed_this_frame = True

def input_system(ecs: EntityComponentSystem) -> None:
	for event in pg.event.get():
		handle_quit(ecs, event)
		handle_wasd(ecs, event)

# ================================================================================================ #

def check_for_food(ecs: EntityComponentSystem):
	food = ecs.query_first(Food, GridPosition)
	if food is None: return False
	_, _, food = food

	return any([food == body for _, _, body in ecs.query(SnakeBody, GridPosition)])

# ================================================================================================ #
# Move Snake System

def spawn_new_head(ecs: EntityComponentSystem, head_grid_position: GridPosition) -> None:
	head_pos = head_grid_position
	direction = ecs.get_resource(Direction)
	dx = (direction == Direction.RIGHT) - (direction == Direction.LEFT)
	dy = (direction == Direction.DOWN) - (direction == Direction.UP)
	new_head_x = (head_pos.x + dx) % GRID_SIZE
	new_head_y = (head_pos.y + dy) % GRID_SIZE
	ecs.create_entity_with(
		SnakeBody(), 
		GridPosition(new_head_x, new_head_y)
	)

def move_snake_system(ecs: EntityComponentSystem) -> None:
	# Get all SnakeBody entities
	snake: list[tuple[int, SnakeBody, GridPosition]] = list(ecs.query(SnakeBody, GridPosition))
	if not snake: return

	# Age each SnakeBody component
	for _, body, _ in snake:
		body.age += 1

	# Sort entities by SnakeBody age
	snake.sort(key = lambda s: s[1].age)

	head_grid_position = snake[0][2]
	spawn_new_head(ecs, head_grid_position)

	if not check_for_food(ecs):
		tail, _, _ = snake[-1]
		ecs.destroy_entity(tail)

	else:
		food = ecs.query_first(Food)
		if food is None: return
		food_entity, _ = food
		ecs.destroy_entity(food_entity)
		ecs.get_resource(Score).increment()

# ================================================================================================ #
# Spawn Food System

def spawn_food(ecs: EntityComponentSystem) -> None:
	if len(list(ecs.query(Food))) > 0: return

	x = randint(0, GRID_SIZE - 1)
	y = randint(0, GRID_SIZE - 1)
	ecs.create_entity_with(Food(), GridPosition(x, y))

# ================================================================================================ #

def check_collision(ecs: EntityComponentSystem) -> None:
	query = list(ecs.query(SnakeBody, GridPosition))
	if len(list(query)) == 0: return

	snake = [pos for _, _, pos in query]
	if len(set(snake)) < len(snake):
		entities = list(ecs.query(SnakeBody))
		for entity, _ in entities:
			ecs.destroy_entity(entity)
		create_snake(ecs)
		ecs.set_resource(Direction.RIGHT)
		score = ecs.get_resource(Score)
		score.current = 0
		score.update_surfaces()

# ================================================================================================ #
# Display System

def display_system(ecs: EntityComponentSystem) -> None:
	window = ecs.get_resource(Window)
	window.surf.fill(Color.BACKGROUND)

	# Draw Ground
	ground = ecs.get_resource(Ground)
	window.surf.blit(ground.surf, ground.rect)

	# Draw Snake
	for _, _, pos in ecs.query(SnakeBody, GridPosition):
		rect = (
			ground.rect.x + pos.x * CELL_SIZE,
			ground.rect.y + pos.y * CELL_SIZE,
			CELL_SIZE,
			CELL_SIZE
		)
		pg.draw.rect(window.surf, Color.SNAKE, rect)

	# Draw Food
	for _, _, pos in ecs.query(Food, GridPosition):
		rect = (
			ground.rect.x + pos.x * CELL_SIZE,
			ground.rect.y + pos.y * CELL_SIZE,
			CELL_SIZE,
			CELL_SIZE
		)
		pg.draw.rect(window.surf, Color.FOOD, rect)

	# Show Scores
	score = ecs.get_resource(Score)
	score.current_rect.center = (
		window.rect.centerx + GROUND_SIZE // 2 + (window.rect.width - GROUND_SIZE) // 4,
		window.rect.centery
	)
	window.surf.blit(score.current_surf, score.current_rect)
	score.best_rect.center = (
		window.rect.centerx - GROUND_SIZE // 2 - (window.rect.width - GROUND_SIZE) // 4,
		window.rect.centery
	)
	window.surf.blit(score.best_surf, score.best_rect)

	# Flip
	pg.display.flip()

# ================================================================================================ #

class Snake:
	def __init__(self):
		pg.init()

		self.ecs = EntityComponentSystem()

		self.set_resources()
		self.set_systems()

	# ================================================== #

	def set_resources(self) -> None:
		self.ecs.set_resource(Window())
		self.ecs.set_resource(pg.time.Clock())
		self.ecs.set_resource(Direction.RIGHT)
		self.ecs.set_resource(Flags())
		self.ecs.set_resource(Ground())
		self.ecs.set_resource(Score())

	def set_systems(self) -> None:
		self.ecs.add_system(startup_system, Stage.STARTUP)

		self.ecs.add_system(input_system, Stage.PRE_UPDATE)

		self.ecs.add_system(spawn_food, Stage.UPDATE)
		self.ecs.add_system(move_snake_system, Stage.UPDATE)

		self.ecs.add_system(check_collision, Stage.POST_UPDATE)
		self.ecs.add_system(reset_direction_change_flag, Stage.POST_UPDATE)

		self.ecs.add_system(display_system, Stage.RENDER)

	# ================================================== #
	# Game Loop

	def run(self) -> None:
		while True:
			self.ecs.get_resource(pg.time.Clock).tick(FPS)
			self.ecs.update()

	# ================================================== #

# ================================================================================================ #

if __name__ == '__main__':
	snake = Snake()
	snake.run()