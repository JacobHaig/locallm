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
    'right': Vec3(1, 0, 0),
}

Opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left',
}

class SnakeGame:
    def __init__(self):
        self.setup_scene()
        self.reset()

    def setup_scene(self):
        Camera.position = (0, 22, -18)
        Camera.rotation = (50, 0, 0)
        Camera.fov = 60

        Entity('ground', model='cube', position=(0, -0.5, 0), scale=(GRID_SIZE, 1, GRID_SIZE),
               color=color.rgb(34, 120, 34), texture='white_cube', origin_y=0.5)

        for i in range(GRID_SIZE + 1):
            pos = (i - GRID_SIZE // 2) * CELL_SIZE
            Entity('grid_line_h', model='cube', position=(0, 0.01, pos),
                   scale=(GRID_SIZE, 0.01, 0.05), color=color.rgb(50, 140, 50))
            Entity('grid_line_v', model='cube', position=(pos, 0.01, 0),
                   scale=(0.05, 0.01, GRID_SIZE), color=color.rgb(50, 140, 50))

        wall_color = color.rgb(80, 80, 80)
        half = GRID_SIZE // 2
        Entity('wall_n', model='cube', position=(0, 0.5, half), scale=(GRID_SIZE + 1, 1, 0.5), color=wall_color)
        Entity('wall_s', model='cube', position=(0, 0.5, -half), scale=(GRID_SIZE + 1, 1, 0.5), color=wall_color)
        Entity('wall_e', model='cube', position=(half, 0.5, 0), scale=(0.5, 1, GRID_SIZE + 1), color=wall_color)
        Entity('wall_w', model='cube', position=(-half, 0.5, 0), scale=(0.5, 1, GRID_SIZE + 1), color=wall_color)

        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                               font='VeraMono.ttf')
        self.speed_text = Text(text='', position=(-0.85, 0.38), scale=1.5, color=color.yellow)
        self.game_over_text = Text(text='', position=(0, 0.5), scale=3, color=color.red,
                                   origin=(0, 0), anchor_v='center')
        self.instructions_text = Text(text='Arrow Keys / WASD to move', position=(0, -0.45), scale=1.5,
                                     color=color.white, origin=(0, 0))

        DirectionalLight(position=(5, 20, -5), rotation=(50, -30, 0), shadows=True)
        AmbientLight(color=color.rgb(60, 60, 80))

    def grid_to_world(self, gx, gz):
        x = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        z = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return Vec3(x, 0.5, z)

    def reset(self):
        if hasattr(self, 'snake_entities'):
            for e in self.snake_entities:
                destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake_entities = []
        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = 'right'
        self.next_direction = 'right'
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.current_speed = SPEED_START

        head_gx, head_gz = self.snake[0]
        head = Entity(model='cube', position=self.grid_to_world(head_gx, head_gz),
                      scale=(0.9, 0.9, 0.9), color=color.rgb(0, 200, 0))
        self.snake_entities.append(head)

        self.score_text.text = 'Score: 0'
        self.speed_text.text = ''
        self.game_over_text.text = ''
        self.instructions_text.enabled = True

        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        self.food_pos = pos
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', position=self.grid_to_world(pos[0], pos[1]),
                                  scale=(0.8, 0.8, 0.8), color=color.red)

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!\nPress R to restart'

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.reset()
            return

        if key in ('up arrow', 'w'):
            if self.direction != Opposite['up']:
                self.next_direction = 'up'
        elif key in ('down arrow', 's'):
            if self.direction != Opposite['down']:
                self.next_direction = 'down'
        elif key in ('left arrow', 'a'):
            if self.direction != Opposite['left']:
                self.next_direction = 'left'
        elif key in ('right arrow', 'd'):
            if self.direction != Opposite['right']:
                self.next_direction = 'right'

    def update(self):
        if self.game_over:
            return

        self.move_timer += time.dt
        if self.move_timer < self.current_speed:
            return

        self.move_timer = 0
        self.direction = self.next_direction

        head_gx, head_gz = self.snake[0]
        dx, dz = 0, 0
        if self.direction == 'up':
            dz = 1
        elif self.direction == 'down':
            dz = -1
        elif self.direction == 'left':
            dx = -1
        elif self.direction == 'right':
            dx = 1

        new_gx = head_gx + dx
        new_gz = head_gz + dz

        # Check wall collision
        if new_gx < 0 or new_gx >= GRID_SIZE or new_gz < 0 or new_gz >= GRID_SIZE:
            self.die()
            return

        # Check self collision
        if (new_gx, new_gz) in self.snake:
            self.die()
            return

        # Move snake
        self.snake.insert(0, (new_gx, new_gz))

        # Check food
        ate = False
        if (new_gx, new_gz) == self.food_pos:
            ate = True
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            self.current_speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            self.speed_text.text = f'Speed: {1.0/self.current_speed:.1f}'
            self.spawn_food()

        if not ate:
            self.snake.pop()

        # Update visuals
        self.update_snake_visuals()

    def update_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            idx = len(self.snake_entities)
            if idx == 0:
                col = color.rgb(0, 200, 0)
            else:
                shade = max(0, 200 - idx * 5)
                col = color.rgb(0, shade, 0)
            e = Entity(model='cube', scale=(0.85, 0.85, 0.85), color=col)
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            self.snake_entities[i].position = self.grid_to_world(gx, gz)

        # Remove extra entities if snake shrank (shouldn't happen but safety)
        while len(self.snake_entities) > len(self.snake):
            destroy(self.snake_entities.pop())

    def die(self):
        self.game_over = True
        self.game_over_text.text = f'GAME OVER\nScore: {self.score}\nPress R to restart'
        self.instructions_text.enabled = False
        # Flash the snake red
        for e in self.snake_entities:
            e.color = color.rgb(200, 0, 0)


game = SnakeGame()
app.run()
