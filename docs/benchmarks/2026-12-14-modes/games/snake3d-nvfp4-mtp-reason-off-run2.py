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

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, -30, 0))
AmbientLight(color=color.gray(0.4), intensity=0.5)

grid_lines = Entity()
for i in range(GRID_SIZE + 1):
    pos = i * CELL_SIZE - GRID_SIZE * CELL_SIZE / 2
    Entity(model='quad', scale=(GRID_SIZE * CELL_SIZE, 0.01), position=(0, 0.01, pos),
           color=color.rgba(100, 100, 100, 80), rotation=(90, 0, 0), parent=grid_lines)
    Entity(model='quad', scale=(0.01, GRID_SIZE * CELL_SIZE), position=(pos, 0.01, 0),
           color=color.rgba(100, 100, 100, 80), rotation=(90, 0, 0), parent=grid_lines)

floor = Entity(
    model='plane',
    scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
    position=(0, 0, 0),
    color=color.rgb(34, 85, 34),
    shader=lit_with_shadows_shader
)

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=color.rgb(80, 50, 20)),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=color.rgb(80, 50, 20)),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=color.rgb(80, 50, 20)),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=color.rgb(80, 50, 20)),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  origin=(-0.5, 0.5))

game_over_text = Text(text='', position=(0, 0.1), scale=4, color=color.red,
                      origin='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.white,
                    origin='center', enabled=False)

start_text = Text(text='Use Arrow Keys or WASD to move', position=(0, -0.35), scale=1.5,
                  color=color.white, origin='center')

def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.5, wz)

class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.snake_entities = []
        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0
        self.score = 0
        self.speed = BASE_SPEED
        self.game_over = False
        self.started = False

        for i in range(3):
            gx = start_x - i
            gz = start_z
            self.snake.append((gx, gz))
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=grid_to_world(gx, gz),
                color=color.rgb(0, 200, 0) if i == 0 else color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        head = self.snake_entities[0]
        head.color = color.rgb(30, 230, 30)
        head.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)

        self.food = None
        self.food_entity = None
        self.spawn_food()

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.enabled = False
        restart_text.enabled = False
        start_text.enabled = True

        self.move_timer = 0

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
        self.food = pos
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=grid_to_world(pos[0], pos[1]) + Vec3(0, 0.1, 0),
            color=color.rgb(255, 50, 50),
            shader=lit_with_shadows_shader
        )
        self.food_entity.rotation_y = 45

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.enabled = True

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update_game(self, dt):
        if self.game_over or not self.started:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed
        if self.move_timer < interval:
            return
        self.move_timer -= interval

        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))

        ate = False
        if self.food and (new_x, new_z) == self.food:
            ate = True
            self.score += 10
            self.grow_pending += 1
            score_text.text = f'Score: {self.score}'
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_INCREMENT / 10)
            speed_text.text = f'Speed: {self.speed:.1f}'
            self.spawn_food()

        if not ate:
            self.snake.pop()

        self.rebuild_snake_visuals()

    def rebuild_snake_visuals(self):
        while len(self.snake_entities) < len(self.snake):
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85),
                color=color.rgb(0, 160, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        while len(self.snake_entities) > len(self.snake):
            e = self.snake_entities.pop()
            destroy(e)

        for i, (gx, gz) in enumerate(self.snake):
            e = self.snake_entities[i]
            e.position = grid_to_world(gx, gz)
            if i == 0:
                e.color = color.rgb(30, 230, 30)
                e.scale = (CELL_SIZE * 0.95, CELL_SIZE * 0.95, CELL_SIZE * 0.95)
            else:
                t = i / max(len(self.snake) - 1, 1)
                g = int(160 - 60 * t)
                e.color = color.rgb(0, g, 0)
                s = CELL_SIZE * (0.85 - 0.2 * t)
                e.scale = (s, s, s)

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.enabled = True
        if self.food_entity:
            self.food_entity.color = color.rgb(150, 150, 150)

game = SnakeGame()

def animate_food():
    if game.food_entity and not game.game_over:
        game.food_entity.rotation_y += time.dt * 90
        game.food_entity.y = grid_to_world(*game.food)[1] + 0.1 + abs(sin(time.time() * 3)) * 0.2

def input(key):
    if game.game_over:
        if key == 'r':
            for e in game.snake_entities:
                destroy(e)
            if game.food_entity:
                destroy(game.food_entity)
            game.reset()
        return

    if not game.started:
        if key in ['up arrow', 'w', 'down arrow', 's', 'left arrow', 'a', 'right arrow', 'd']:
            game.started = True
            start_text.enabled = False

    if key == 'up arrow' or key == 'w':
        game.set_direction((0, 1))
    elif key == 'down arrow' or key == 's':
        game.set_direction((0, -1))
    elif key == 'left arrow' or key == 'a':
        game.set_direction((-1, 0))
    elif key == 'right arrow' or key == 'd':
        game.set_direction((1, 0))

def update():
    game.update_game(time.dt)
    animate_food()

app.run()
