from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=30, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.02),
        position=(0, 0.01, pos),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, half + 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
       position=(0, wall_height / 2, -half - 0.15), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.15, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.15, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(0, 0),
                  scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0.1), origin='center',
                      scale=3, color=color.red, visible=False)
restart_text = Text(text='', position=(0, -0.1), origin='center',
                    scale=2, color=color.yellow, visible=False)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return wx, wz


class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.init()

    def init(self):
        self.clear()
        self.score = 0
        self.speed = BASE_SPEED
        self.game_over = False
        self.paused = False

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0

        score_text.text = 'Score: 0'
        game_over_text.visible = False
        restart_text.visible = False

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                col = color.from_hex('#00cc00')
                scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
            else:
                shade = max(0.3, 1.0 - i * 0.02)
                col = color.rgb(int(0 * shade), int(180 * shade), int(0 * shade))
                scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8)
            e = Entity(model='cube', position=(wx, scale[1] / 2 + 0.05, wz),
                       scale=scale, color=col, shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.spawn_food()
        invoke(self.game_loop, delay=1.0 / self.speed)

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        gx, gz = random.choice(free)
        wx, wz = grid_to_world(gx, gz)
        self.food_entity = Entity(model='cube', position=(wx, 0.4, wz),
                                  scale=(CELL_SIZE * 0.6, CELL_SIZE * 0.6, CELL_SIZE * 0.6),
                                  color=color.red, shader=lit_with_shadows_shader)
        self.food_entity.rotation_y = 45

    def game_loop(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        new_head = (new_x, new_z)

        body_to_check = self.snake[:-1] if self.grow_pending <= 0 else self.snake
        if new_head in body_to_check:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if self.food_entity:
            fx, fz = grid_to_world(*self.food_entity.position.to_tuple()[:1],
                                         self.food_entity.position.to_tuple()[2])
            wx, wz = grid_to_world(new_x, new_z)
            if abs(wx - fx) < 0.1 and abs(wz - fz) < 0.1:
                ate = True

        if ate:
            self.score += 1
            self.grow_pending += 1
            score_text.text = f'Score: {self.score}'
            destroy(self.food_entity)
            self.food_entity = None
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT)
            self.spawn_food()
        else:
            self.snake.pop()

        if self.grow_pending > 0:
            self.grow_pending -= 1

        self.update_visuals()

        if not self.game_over:
            invoke(self.game_loop, delay=1.0 / self.speed)

    def update_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            i = len(self.snake_entities)
            shade = max(0.3, 1.0 - i * 0.02)
            col = color.rgb(int(0 * shade), int(180 * shade), int(0 * shade))
            scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8)
            e = Entity(model='cube', scale=scale, color=col,
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            e = self.snake_entities[i]
            if i == 0:
                e.position = (wx, CELL_SIZE * 0.7 / 2 + 0.05, wz)
                e.scale = (CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9)
                e.color = color.from_hex('#00cc00')
            else:
                e.position = (wx, CELL_SIZE * 0.6 / 2 + 0.05, wz)
                e.scale = (CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8)
                shade = max(0.3, 1.0 - i * 0.015)
                e.color = color.rgb(int(0 * shade), int(180 * shade), int(0 * shade))

        if self.food_entity:
            self.food_entity.rotation_y += 2

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.visible = True
        restart_text.text = 'Press R to restart'
        restart_text.visible = True
        for e in self.snake_entities:
            e.color = color.from_hex('#660000')


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.init()
        return

    if key in ('up arrow', 'w'):
        if game.direction != (0, 1):
            game.next_direction = (0, -1)
    elif key in ('down arrow', 's'):
        if game.direction != (0, -1):
            game.next_direction = (0, 1)
    elif key in ('left arrow', 'a'):
        if game.direction != (-1, 0):
            game.next_direction = (-1, 0)
    elif key in ('right arrow', 'd'):
        if game.direction != (1, 0):
            game.next_direction = (1, 0)


app.run()
