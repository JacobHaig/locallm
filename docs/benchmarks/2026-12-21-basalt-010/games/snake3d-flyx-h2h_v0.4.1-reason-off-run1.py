from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BOARD_COLOR = color.gray
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
WALL_COLOR = color.dark_gray

window.title = '3D Snake'
window.color = color.rgb(30, 30, 50)
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -14)
camera.rotation = (50, 0, 0)
camera.fov = 55

board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.5, 0), color=color.rgb(60, 120, 60), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=board)
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='line', points=[(pos, 0.01, -GRID_SIZE * CELL_SIZE / 2),
                                 (pos, 0.01, GRID_SIZE * CELL_SIZE / 2)],
           color=color.rgb(80, 150, 80), scale=0.02, parent=grid_lines)
    Entity(model='line', points=[(-GRID_SIZE * CELL_SIZE / 2, 0.01, pos),
                                 (GRID_SIZE * CELL_SIZE / 2, 0.01, pos)],
           color=color.rgb(80, 150, 80), scale=0.02, parent=grid_lines)

wall_thickness = 0.5
wall_height = 1.0
walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(0, wall_height / 2 - 0.5, GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2),
                    color=WALL_COLOR))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(0, wall_height / 2 - 0.5, -GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2),
                    color=WALL_COLOR))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    position=(GRID_SIZE * CELL_SIZE / 2 + wall_thickness / 2, wall_height / 2 - 0.5, 0),
                    color=WALL_COLOR))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    position=(-GRID_SIZE * CELL_SIZE / 2 - wall_thickness / 2, wall_height / 2 - 0.5, 0),
                    color=WALL_COLOR))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0))
speed_text = Text(text='', position=(0.85, 0.45), scale=1.2, color=color.yellow, origin=(0.5, 0.5))

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        self.game_over = False
        self.score = 0
        self.speed = 5.0
        self.move_timer = 0
        self.direction = Vec3(1, 0, 0)
        self.next_direction = Vec3(1, 0, 0)
        self.snake_segments = []
        self.snake_entities = []
        self.food_entity = None

        start_x = 0
        start_z = 0
        for i in range(3):
            seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                         position=(start_x * CELL_SIZE, 0, start_z * CELL_SIZE),
                         color=SNAKE_COLOR)
            self.snake_segments.append((start_x - i, 0))
            self.snake_entities.append(seg)

        self.snake_entities[0].color = color.rgb(0, 200, 0)

        score_text.text = 'Score: 0'
        game_over_text.text = ''
        speed_text.text = f'Speed: {self.speed:.1f}'

        self.spawn_food()

    def grid_to_world(self, gx, gz):
        return (gx * CELL_SIZE, 0, gz * CELL_SIZE)

    def spawn_food(self):
        occupied = set(self.snake_segments)
        free_cells = []
        for x in range(-GRID_SIZE // 2, GRID_SIZE // 2):
            for z in range(-GRID_SIZE // 2, GRID_SIZE // 2):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if free_cells:
            pos = random.choice(free_cells)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                      position=self.grid_to_world(pos[0], pos[1]),
                                      color=FOOD_COLOR)
            self.food_entity.rotation_y = 45
            self.food_pos = pos
        else:
            self.trigger_game_over()

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        for seg in self.snake_entities:
            seg.color = color.rgb(150, 50, 50)

    def set_direction(self, new_dir):
        if not self.game_over:
            opposite = (new_dir.x == -self.direction.x and new_dir.z == -self.direction.z)
            if not opposite:
                self.next_direction = new_dir

    def update_snake(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < 1.0 / self.speed:
            return

        self.move_timer = 0
        self.direction = self.next_direction

        head_x, head_z = self.snake_segments[0]
        new_head = (head_x + self.direction.x, head_z + self.direction.z)

        half = GRID_SIZE // 2
        if new_head[0] < -half or new_head[0] >= half or new_head[1] < -half or new_head[1] >= half:
            self.trigger_game_over()
            return

        if new_head in self.snake_segments:
            self.trigger_game_over()
            return

        ate = False
        if hasattr(self, 'food_pos') and new_head == self.food_pos:
            ate = True
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed += 0.3
            speed_text.text = f'Speed: {self.speed:.1f}'

        self.snake_segments.insert(0, new_head)

        new_seg = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                         position=self.grid_to_world(new_head[0], new_head[1]),
                         color=SNAKE_COLOR)
        self.snake_entities.insert(0, new_seg)

        if not ate:
            self.snake_segments.pop()
            old_seg = self.snake_entities.pop()
            destroy(old_seg)
        else:
            self.spawn_food()

        for i, seg in enumerate(self.snake_entities):
            if i == 0:
                seg.color = color.rgb(0, 200, 0)
            else:
                brightness = max(0.3, 1.0 - i * 0.03)
                seg.color = color.rgb(int(50 * brightness), int(200 * brightness), int(50 * brightness))

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.2 + 0.1 * sin(time.real_time * 3)

    def input(self, key):
        if key in ('up', 'w'):
            self.set_direction(Vec3(0, 0, 1))
        elif key in ('down', 's'):
            self.set_direction(Vec3(0, 0, -1))
        elif key in ('left', 'a'):
            self.set_direction(Vec3(-1, 0, 0))
        elif key in ('right', 'd'):
            self.set_direction(Vec3(1, 0, 0))
        elif key == 'r':
            for seg in self.snake_entities:
                destroy(seg)
            if self.food_entity:
                destroy(self.food_entity)
            self.restart()

game = SnakeGame()

def update():
    game.update_snake(time.dt)

def input(key):
    game.input(key)

app.run()
