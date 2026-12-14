from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

Entity.default_shader = lit_with_shadows_shader

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.003

directions = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left',
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}

class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        Camera.position = (0, 22, -18)
        Camera.rotation = (50, 0, 0)
        Camera.fov = 50

        Entity('ground', model='cube', position=(0, -0.5, 0),
               scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               color=color.from_hex('#2d5a27'),
               texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE))

        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if (i + j) % 2 == 0:
                    Entity(parent=self, name='tile', model='cube',
                           position=self.grid_to_world(i, j),
                           scale=(CELL_SIZE, 0.01, CELL_SIZE),
                           position=(self.grid_to_world(i, j).x, 0.01, self.grid_to_world(i, j).z),
                           color=color.from_hex('#3a6b34'))

        wall_color = color.from_hex('#8B4513')
        half = GRID_SIZE * CELL_SIZE / 2
        wall_h = 1.0
        Entity('wall_n', model='cube', position=(0, wall_h / 2, half + 0.25),
               scale=(GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5), color=wall_color)
        Entity('wall_s', model='cube', position=(0, wall_h / 2, -half - 0.25),
               scale=(GRID_SIZE * CELL_SIZE + 1, wall_h, 0.5), color=wall_color)
        Entity('wall_e', model='cube', position=(half + 0.25, wall_h / 2, 0),
               scale=(0.5, wall_h, GRID_SIZE * CELL_SIZE + 1), color=wall_color)
        Entity('wall_w', model='cube', position=(-half - 0.25, wall_h / 2, 0),
               scale=(0.5, wall_h, GRID_SIZE * CELL_SIZE + 1), color=wall_color)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               origin=(-0.5, 0.5), scale=2, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0.5),
                                    origin=(0, 0), scale=3, color=color.red)

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.5, wz)

    def reset(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        if hasattr(self, 'tile_entities'):
            for e in self.tile_entities:
                destroy(e)

        self.tile_entities = []
        half = GRID_SIZE * CELL_SIZE / 2
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                if (i + j) % 2 == 0:
                    pos = self.grid_to_world(i, j)
                    e = Entity(model='cube', position=(pos.x, 0.01, pos.z),
                               scale=(CELL_SIZE, 0.01, CELL_SIZE),
                               color=color.from_hex('#3a6b34'))
                    self.tile_entities.append(e)

        self.snake = [(10, 10), (10, 9), (10, 8)]
        self.direction = 'up'
        self.next_direction = 'up'
        self.score = 0
        self.speed = SPEED_START
        self.game_over = False
        self.move_timer = 0
        self.game_over_text.text = ''
        self.score_text.text = 'Score: 0'

        self.snake_entities = []
        for idx, (gx, gy) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gy)
            if idx == 0:
                col = color.from_hex('#00cc00')
            else:
                col = color.from_hex('#009900')
            e = Entity(model='cube', position=pos, scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       color=col)
            self.snake_entities.append(e)

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) not in occupied:
                    free.append((x, y))
        if not free:
            self.end_game("You Win!")
            return
        self.food_pos = random.choice(free)
        pos = self.grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', position=pos,
                                   scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                   color=color.red)

    def end_game(self, msg='Game Over! Press R to restart'):
        self.game_over = True
        self.game_over_text.text = msg

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset()
            return

        if key in key_map:
            new_dir = key_map[key]
            if new_dir != opposite[self.direction]:
                self.next_direction = new_dir

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0

        self.direction = self.next_direction
        head = self.snake[0]
        delta = directions[self.direction]
        new_head = (head[0] + int(delta.x), head[2] + int(delta.z))

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)
        ate = (new_head == self.food_pos)

        if ate:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            self.spawn_food()

        pos = self.grid_to_world(*new_head)
        head_entity = Entity(model='cube', position=pos,
                             scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                             color=color.from_hex('#00ff00'))
        self.snake_entities.insert(0, head_entity)

        if not ate:
            tail = self.snake.pop()
            if self.snake_entities:
                destroy(self.snake_entities[-1])
                self.snake_entities.pop()

        for idx, e in enumerate(self.snake_entities):
            if idx == 0:
                e.color = color.from_hex('#00ff00')
            else:
                e.color = color.from_hex('#009900')

        if hasattr(self, 'food_entity'):
            self.food_entity.y = 0.5 + abs(sin(time.real_time * 3)) * 0.2
            self.food_entity.rotation_y += time.dt * 90


game = SnakeGame()
app.run()
