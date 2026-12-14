from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.rgb(80, 80, 80)
FLOOR_COLOR = color.rgb(34, 85, 34)
SNAKE_HEAD_COLOR = color.rgb(0, 200, 0)
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 50

Direction3d = Vec3
UP = Vec3(0, 1, 0)

class Game:
    def __init__(self):
        self.entities_to_remove = []
        self.init()

    def init(self):
        self.snake = []
        self.snake_meshes = []
        self.food = None
        self.food_mesh = None
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.paused = False
        self.move_timer = 0
        self.current_speed = BASE_SPEED
        self.score_text = Text(text='', position=(-0.85, 0.45), scale=1.5, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0.05), scale=2, color=color.red,
                                    origin=(0, 0), anchor_v='center')
        self.restart_text = Text(text='', position=(0, -0.1), scale=1.2, color=color.yellow,
                                  origin=(0, 0), anchor_v='center')
        self.build_board()
        self.spawn_snake()
        self.spawn_food()
        self.update_score_text()

    def build_board(self):
        floor = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
                       position=(0, -0.5, 0), color=FLOOR_COLOR,
                       shader=lit_with_shadows_shader, texture_scale=(GRID_SIZE, GRID_SIZE))

        grid_line_color = color.rgb(50, 120, 50)
        half = GRID_SIZE * CELL_SIZE / 2
        for i in range(GRID_SIZE + 1):
            pos = -half + i * CELL_SIZE
            Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.02),
                   position=(0, -0.49, pos), color=grid_line_color)
            Entity(model='plane', scale=(0.02, 1, GRID_SIZE * CELL_SIZE),
                   position=(pos, -0.49, 0), color=grid_line_color)

        wall_height = 1.0
        wall_thickness = 0.3
        for x, z, sx, sz in [
            (0, half + wall_thickness / 2, GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_thickness),
            (0, -half - wall_thickness / 2, GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_thickness),
            (half + wall_thickness / 2, 0, wall_thickness, GRID_SIZE * CELL_SIZE),
            (-half - wall_thickness / 2, 0, wall_thickness, GRID_SIZE * CELL_SIZE),
        ]:
            Entity(model='cube', scale=(sx, wall_height, sz),
                   position=(x, wall_height / 2 - 0.5, z), color=WALL_COLOR,
                   shader=lit_with_shadows_shader)

    def grid_to_world(self, gx, gz):
        half = GRID_SIZE * CELL_SIZE / 2
        wx = -half + gx * CELL_SIZE + CELL_SIZE / 2
        wz = -half + gz * CELL_SIZE + CELL_SIZE / 2
        return (wx, 0, wz)

    def spawn_snake(self):
        mid = GRID_SIZE // 2
        start_positions = [(mid - 1, mid), (mid - 2, mid), (mid - 3, mid)]
        for i, (gx, gz) in enumerate(start_positions):
            wx, wy, wz = self.grid_to_world(gx, gz)
            if i == 0:
                c = SNAKE_HEAD_COLOR
                s = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
            else:
                c = SNAKE_COLOR
                s = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
            e = Entity(model='cube', position=(wx, s[1] / 2, wz), scale=s,
                       color=c, shader=lit_with_shadows_shader)
            self.snake.append((gx, gz))
            self.snake_meshes.append(e)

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
        wx, wy, wz = self.grid_to_world(pos[0], pos[1])
        self.food = pos
        self.food_mesh = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                 position=(wx, CELL_SIZE * 0.35 + 0.1, wz),
                                 color=FOOD_COLOR, shader=lit_with_shadows_shader)
        self.food_anim_timer = 0

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def move_snake(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        head_x, head_z = self.snake[0]
        new_x = head_x + dx
        new_z = head_z + dz

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.end_game()
            return

        if (new_x, new_z) in self.snake:
            self.end_game()
            return

        self.snake.insert(0, (new_x, new_z))

        ate = (new_x == self.food[0] and new_z == self.food[1])

        if ate:
            self.score += 1
            self.update_score_text()
            self.current_speed = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)
            self.destroy(self.food_mesh)
            self.food_mesh = None
            self.spawn_food()
        else:
            self.snake.pop()

        self.rebuild_snake_meshes()

    def rebuild_snake_meshes(self):
        while len(self.snake_meshes) < len(self.snake):
            e = Entity(model='cube', color=SNAKE_COLOR, shader=lit_with_shadows_shader)
            self.snake_meshes.append(e)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wy, wz = self.grid_to_world(gx, gz)
            if i == 0:
                s = (CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9)
                self.snake_meshes[i].color = SNAKE_HEAD_COLOR
            else:
                s = (CELL_SIZE * 0.85, CELL_SIZE * 0.85, CELL_SIZE * 0.85)
                self.snake_meshes[i].color = SNAKE_COLOR
            self.snake_meshes[i].scale = s
            self.snake_meshes[i].position = (wx, s[1] / 2, wz)
            self.snake_meshes[i].enabled = True

    def end_game(self):
        self.game_over = True
        self.game_over_text.text = 'GAME OVER'
        self.restart_text.text = 'Press R to restart'
        for m in self.snake_meshes:
            m.color = color.rgb(150, 50, 50)

    def win(self):
        self.game_over = True
        self.game_over_text.text = 'YOU WIN!'
        self.restart_text.text = 'Press R to restart'

    def restart(self):
        for m in self.snake_meshes:
            destroy(m)
        self.snake_meshes.clear()
        self.snake.clear()
        if self.food_mesh:
            destroy(self.food_mesh)
            self.food_mesh = None
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.current_speed = BASE_SPEED
        self.move_timer = 0
        self.game_over_text.text = ''
        self.restart_text.text = ''
        self.update_score_text()
        self.spawn_snake()
        self.spawn_food()

    def update(self):
        if self.game_over:
            return

        if self.food_mesh:
            self.food_anim_timer += time.dt
            self.food_mesh.rotation_y += 90 * time.dt
            self.food_mesh.y = CELL_SIZE * 0.35 + 0.1 + 0.15 * abs(sin(self.food_anim_timer * 3))

        self.move_timer += time.dt
        if self.move_timer >= self.current_speed:
            self.move_timer = 0
            self.move_snake()

game = Game()

def input(key):
    if game.game_over:
        if key == 'r':
            game.restart()
        return

    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))

app.run()
