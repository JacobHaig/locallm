from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
Direction = Vec3

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a33')
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.02, GRID_SIZE * CELL_SIZE), position=(pos, 0.01, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.02), position=(0, 0.01, pos), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), position=(0, wall_height / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2), position=(0, wall_height / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(half + 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4), position=(-half - 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

Direction.up = Direction(0, 0, 1)
Direction.down = Direction(0, 0, -1)
Direction.left = Direction(-1, 0, 0)
Direction.right = Direction(1, 0, 0)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5, color=color.yellow, origin=(0, 0), enabled=False)

class SnakeGame:
    def __init__(self):
        self.snake = []
        self.food = None
        self.food_entity = None
        self.direction = Direction.right
        self.next_direction = Direction.right
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.move_interval = 1.0 / INITIAL_SPEED
        self.snake_entities = []
        self.reset()

    def grid_to_world(self, gx, gy):
        x = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(x, 0.5, z)

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            self.snake.append((start_x - i, start_y))

        self.direction = Direction.right
        self.next_direction = Direction.right
        self.score = 0
        self.game_over = False
        self.move_interval = 1.0 / INITIAL_SPEED
        self.move_timer = 0

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        for i, (gx, gy) in enumerate(self.snake):
            world_pos = self.grid_to_world(gx, gy)
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                           position=world_pos, color=color.from_hex('#00cc44'),
                           shader=lit_with_shadows_shader)
            else:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                           position=world_pos, color=color.from_hex('#009933'),
                           shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE) if (x, y) not in occupied]
        if not free_cells:
            self.end_game()
            return
        self.food = random.choice(free_cells)
        world_pos = self.grid_to_world(*self.food)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=world_pos + Vec3(0, 0.2, 0), color=color.red,
                                  shader=lit_with_shadows_shader)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = self.grid_to_world(*self.food).y + 0.2 + 0.1 * sin(time.real_time * 3)

        self.move_timer += dt
        if self.move_timer >= self.move_interval:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        new_x = head_x + int(self.direction.x)
        new_y = head_y + int(self.direction.z)

        if new_x < 0 or new_x >= GRID_SIZE or new_y < 0 or new_y >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_y) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_y))

        if (new_x, new_y) == self.food:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
            self.move_interval = max(1.0 / MAX_SPEED, self.move_interval - SPEED_INCREMENT / INITIAL_SPEED)
        else:
            self.snake.pop()

        self.update_visuals()

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            world_pos = self.grid_to_world(*self.snake[-1])
            e = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                       position=world_pos, color=color.from_hex('#009933'),
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, (gx, gy) in enumerate(self.snake):
            world_pos = self.grid_to_world(gx, gy)
            if i == 0:
                self.snake_entities[i].position = world_pos
                self.snake_entities[i].color = color.from_hex('#00ff55')
                self.snake_entities[i].scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                self.snake_entities[i].position = world_pos
                self.snake_entities[i].color = color.from_hex('#009933')
                self.snake_entities[i].scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8)

    def set_direction(self, new_dir):
        if self.game_over:
            return
        if (new_dir.x + self.direction.x == 0 and new_dir.z + self.direction.z == 0):
            return
        self.next_direction = new_dir

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction(Direction.up)
    elif key in ('down arrow', 's'):
        game.set_direction(Direction.down)
    elif key in ('left arrow', 'a'):
        game.set_direction(Direction.left)
    elif key in ('right arrow', 'd'):
        game.set_direction(Direction.right)
    elif key == 'r':
        game.reset()

def update(dt):
    game.update(dt)

app.run()
