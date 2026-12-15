from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_COLOR = color.rgb(34, 85, 34)
SNAKE_COLOR = color.rgb(0, 200, 50)
SNAKE_HEAD_COLOR = color.rgb(100, 255, 100)
FOOD_COLOR = color.rgb(255, 50, 50)
WALL_COLOR = color.rgb(100, 70, 40)

camera.position = (0, 22, 18)
camera.rotation = (50, 0, 0)
camera.fov = 50

window.title = '3D Snake'
window.color = color.rgb(20, 20, 30)

board = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
               y=-0.05, color=BOARD_COLOR, texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    h_line = Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
                    y=0.01, z=pos, color=color.rgb(50, 110, 50))
    v_line = Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
                    y=0.01, x=pos, color=color.rgb(50, 110, 50))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=-half - wall_thickness / 2, color=WALL_COLOR),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           y=wall_height / 2, z=half + wall_thickness / 2, color=WALL_COLOR),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=-half - wall_thickness / 2, color=WALL_COLOR),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           y=wall_height / 2, x=half + wall_thickness / 2, color=WALL_COLOR),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0))
speed_text = Text(text='', position=(0.85, 0.45), scale=1.2, color=color.yellow, origin=(0.5, 0.5))


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_segments = []
        self.snake_entities = []
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food_entity = None
        self.food_pos = None
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.base_speed = 0.25
        self.current_speed = self.base_speed
        self.speed_increment = 0.003
        self.min_speed = 0.08

        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            seg = (start_x - i, start_y)
            self.snake_segments.append(seg)
            ent = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                         y=CELL_SIZE * 0.45, color=SNAKE_COLOR)
            self.update_entity_position(ent, seg)
            self.snake_entities.append(ent)

        if self.snake_entities:
            self.snake_entities[0].color = SNAKE_HEAD_COLOR

        self.spawn_food()
        score_text.text = 'Score: 0'
        game_over_text.text = ''
        speed_text.text = f'Speed: {self.current_speed:.2f}s'

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

    def update_entity_position(self, entity, grid_pos):
        wx, wz = self.grid_to_world(grid_pos[0], grid_pos[1])
        entity.x = wx
        entity.z = wz

    def spawn_food(self):
        occupied = set(self.snake_segments)
        free_cells = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free_cells.append((x, y))

        if not free_cells:
            self.trigger_game_over()
            return

        self.food_pos = random.choice(free_cells)
        wx, wz = self.grid_to_world(self.food_pos[0], self.food_pos[1])

        if self.food_entity:
            destroy(self.food_entity)

        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  y=CELL_SIZE * 0.35 + 0.1, color=FOOD_COLOR)
        self.food_entity.x = wx
        self.food_entity.z = wz

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        for ent in self.snake_entities:
            ent.color = color.rgb(150, 50, 50)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head = self.snake_segments[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        # Check wall collision
        if new_head[0] < 0 or new_head[0] >= GRID_SIZE or new_head[1] < 0 or new_head[1] >= GRID_SIZE:
            self.trigger_game_over()
            return

        # Check self collision
        if new_head in self.snake_segments:
            self.trigger_game_over()
            return

        # Insert new head
        self.snake_segments.insert(0, new_head)

        # Check food
        ate = False
        if new_head == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            ate = True
            self.current_speed = max(self.min_speed, self.current_speed - self.speed_increment)
            speed_text.text = f'Speed: {self.current_speed:.2f}s'
            self.spawn_food()

        if not ate:
            # Remove tail
            removed = self.snake_segments.pop()

        # Rebuild entities
        self.rebuild_snake_visuals()

    def rebuild_snake_visuals(self):
        # Destroy old entities
        for ent in self.snake_entities:
            destroy(ent)
        self.snake_entities = []

        for i, seg in enumerate(self.snake_segments):
            ent = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                         y=CELL_SIZE * 0.45, color=SNAKE_COLOR)
            self.update_entity_position(ent, seg)
            if i == 0:
                ent.color = SNAKE_HEAD_COLOR
            elif i == len(self.snake_segments) - 1:
                ent.color = color.rgb(0, 150, 30)
            else:
                # Gradient effect
                t = i / max(len(self.snake_segments) - 1, 1)
                r = int(0 + t * 0)
                g = int(200 - t * 80)
                b = int(50 - t * 30)
                ent.color = color.rgb(r, g, b)
            self.snake_entities.append(ent)

    def update(self, time_elapsed):
        if self.game_over:
            return

        self.move_timer += time_elapsed
        if self.move_timer >= self.current_speed:
            self.move_timer = 0
            self.step()

        # Rotate food for visual effect
        if self.food_entity and not self.game_over:
            self.food_entity.rotation_y += 90 * time_elapsed
            self.food_entity.y = CELL_SIZE * 0.35 + 0.1 + 0.1 * sin(time.clock * 3)


game = SnakeGame()


def input(key):
    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))
    elif key == 'r':
        # Clean up
        for ent in game.snake_entities:
            destroy(ent)
        if game.food_entity:
            destroy(game.food_entity)
        game.reset()


def update():
    game.update(time.dt)


app.run()
