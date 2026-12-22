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

Direction = {
    'up': Vec3(0, 0, 1),
    'down': Vec3(0, 0, -1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0)
}

OPPOSITE = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left'
}

KEY_MAP = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right'
}

class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        Camera.position = (0, 22, -14)
        Camera.rotation = (55, 0, 0)
        Camera.fov = 50

        Entity('ground', model='square', scale=(GRID_SIZE * CELL_SIZE, GRID_SIZE * CELL_SIZE),
               position=(0, -0.01, 0), rotation=(90, 0, 0), color=color.rgb(34, 85, 34),
               shader=lit_with_shadows_shader)

        for i in range(GRID_SIZE + 1):
            pos = (i - GRID_SIZE // 2) * CELL_SIZE
            Entity('grid_h', model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
                   position=(0, 0, pos), color=color.rgb(50, 120, 50))
            Entity('grid_v', model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
                   position=(pos, 0, 0), color=color.rgb(50, 120, 50))

        wall_color = color.rgb(100, 100, 100)
        half = GRID_SIZE * CELL_SIZE / 2
        Entity('wall_n', model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, 0.5, 0.25),
               position=(0, 0.25, half), color=wall_color)
        Entity('wall_s', model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.5, 0.5, 0.25),
               position=(0, 0.25, -half), color=wall_color)
        Entity('wall_e', model='cube', scale=(0.25, 0.5, GRID_SIZE * CELL_SIZE + 0.5),
               position=(half, 0.25, 0), color=wall_color)
        Entity('wall_w', model='cube', scale=(0.25, 0.5, GRID_SIZE * CELL_SIZE + 0.5),
               position=(-half, 0.25, 0), color=wall_color)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                               scale=2, color=color.white)
        self.speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                               scale=1.5, color=color.gray)
        self.game_over_text = Text(text='', position=(0, 0), origin='center',
                                   scale=3, color=color.red, visible=False)
        self.start_text = Text(text='Use WASD or Arrow Keys to play', position=(0, -0.4),
                               origin='center', scale=1.5, color=color.yellow)

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.25, wz)

    def reset(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.snake = [(10, 10), (10, 9), (10, 8)]
        self.direction = 'up'
        self.next_direction = 'up'
        self.score = 0
        self.game_over = False
        self.started = False
        self.move_timer = 0
        self.speed = SPEED_START

        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i == 0:
                e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.5, CELL_SIZE * 0.9),
                           position=pos, color=color.rgb(0, 200, 0))
            else:
                shade = max(80, 200 - i * 5)
                e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.45, CELL_SIZE * 0.85),
                           position=pos, color=color.rgb(0, shade, 0))
            self.snake_entities.append(e)

        self.spawn_food()
        self.score_text.text = 'Score: 0'
        self.speed_text.text = ''
        self.game_over_text.visible = False
        self.start_text.visible = True

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        pos = self.grid_to_world(*self.food_pos)
        if hasattr(self, 'food_entity'):
            self.food_entity.position = pos
        else:
            self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                      position=pos, color=color.rgb(255, 50, 50))

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER\nPress R to restart'
        self.game_over_text.visible = True
        self.start_text.visible = False

    def input(self, key):
        if key == 'r':
            self.reset()
            return

        if self.game_over:
            return

        if key in KEY_MAP:
            new_dir = KEY_MAP[key]
            if new_dir != OPPOSITE[self.direction]:
                self.next_direction = new_dir
            if not self.started:
                self.started = True
                self.start_text.visible = False

    def update(self):
        if self.game_over or not self.started:
            return

        self.move_timer += time.dt
        if self.move_timer < self.speed:
            return

        self.move_timer = 0
        self.direction = self.next_direction

        head_gx, head_gz = self.snake[0]
        dx, dz = Direction[self.direction].x, Direction[self.direction].z
        new_gx = head_gx + int(dx)
        new_gz = head_gz + int(dz)

        if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
            self.end_game()
            return

        if (new_gx, new_gz) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_gx, new_gz))
        new_pos = self.grid_to_world(new_gx, new_gz)

        if (new_gx, new_gz) == self.food_pos:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            self.speed_text.text = f'Speed: {1/self.speed:.1f} steps/s'
            self.spawn_food()
            # Add new segment (don't remove tail)
            tail_gx, tail_gz = self.snake[-1]
            tail_pos = self.grid_to_world(tail_gx, tail_gz)
            idx = len(self.snake_entities)
            shade = max(80, 200 - idx * 5)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.45, CELL_SIZE * 0.85),
                       position=tail_pos, color=color.rgb(0, shade, 0))
            self.snake_entities.append(e)
        else:
            # Remove tail
            removed = self.snake.pop()
            if self.snake_entities:
                destroy(self.snake_entities.pop())

        # Update positions
        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            self.snake_entities[i].position = pos

        # Rotate head to face direction
        if self.direction == 'up':
            self.snake_entities[0].rotation_y = 0
        elif self.direction == 'down':
            self.snake_entities[0].rotation_y = 180
        elif self.direction == 'left':
            self.snake_entities[0].rotation_y = 90
        elif self.direction == 'right':
            self.snake_entities[0].rotation_y = -90

        # Pulse food
        if hasattr(self, 'food_entity'):
            s = CELL_SIZE * 0.7 + 0.05 * sin(time.time() * 5)
            self.food_entity.scale = (s, s, s)


game = SnakeGame()
app.run()
