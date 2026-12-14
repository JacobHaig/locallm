from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.008
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (50, 0, 0)
camera.fov = 60

DirectionalLight(y=30, shadows=True, rotation=(50, 30, 0))
AmbientLight(intensity=0.4)

def create_material(color):
    mat = Entity(parent=scene, model='sphere', scale=0.01, color=color)
    mat.shader = lit_with_shadows_shader
    return mat

floor_mat = Entity(parent=scene, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
                   position=(0, -0.05, 0), color=color.rgb(34, 120, 34),
                   shader=lit_with_shadows_shader)

grid_line_mat = color.rgb(28, 100, 28)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(parent=scene, model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, -0.04, 0), color=grid_line_mat)
    Entity(parent=scene, model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, -0.04, pos), color=grid_line_mat)

wall_color = color.rgb(80, 80, 80)
wall_height = 0.5
half = GRID_SIZE * CELL_SIZE / 2
Entity(parent=scene, model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, half + 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(parent=scene, model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.2),
       position=(0, wall_height / 2, -half - 0.1), color=wall_color, shader=lit_with_shadows_shader)
Entity(parent=scene, model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(half + 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)
Entity(parent=scene, model='cube', scale=(0.2, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
       position=(-half - 0.1, wall_height / 2, 0), color=wall_color, shader=lit_with_shadows_shader)

snake_material = Entity(parent=scene, model='sphere', scale=0.01, color=color.rgb(0, 200, 50),
                        shader=lit_with_shadows_shader)
head_material = Entity(parent=scene, model='sphere', scale=0.01, color=color.rgb(0, 255, 80),
                       shader=lit_with_shadows_shader)
food_material = Entity(parent=scene, model='sphere', scale=0.01, color=color.rgb(255, 50, 50),
                       shader=lit_with_shadows_shader)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red,
                      origin=(0, 0), font='Consolas')
restart_text = Text(text='', position=(0, -0.15), scale=1.5, color=color.yellow,
                    origin=(0, 0), font='Consolas')
speed_text = Text(text='', position=(0.6, 0.45), scale=1.5, color=color.white,
                  font='Consolas')

class SnakeGame:
    def __init__(self):
        self.snake_entities = []
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(GRID_SIZE // 2, GRID_SIZE // 2)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0
        self.speed = INITIAL_SPEED

        self.create_head()
        self.create_body_segment(self.snake[0])
        self.spawn_food()

        score_text.text = 'Score: 0'
        game_over_text.text = ''
        restart_text.text = ''
        speed_text.text = ''

    def grid_to_world(self, gx, gy):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gy - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (wx, 0.4, wz)

    def create_head(self):
        pos = self.grid_to_world(self.snake[0][0], self.snake[0][1])
        head = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=pos,
                      color=color.rgb(0, 255, 80), shader=lit_with_shadows_shader)
        eye_l = Entity(parent=head, model='sphere', scale=0.15, position=(-0.2, 0.15, 0.35),
                       color=color.black)
        eye_r = Entity(parent=head, model='sphere', scale=0.15, position=(0.2, 0.15, 0.35),
                       color=color.black)
        self.snake_entities.append(head)

    def create_body_segment(self, grid_pos):
        pos = self.grid_to_world(grid_pos[0], grid_pos[1])
        seg = Entity(model='cube', scale=(0.75, 0.75, 0.75), position=pos,
                     color=color.rgb(0, 180, 50), shader=lit_with_shadows_shader)
        self.snake_entities.append(seg)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                      if (x, y) not in occupied]
        if not free_cells:
            self.win()
            return
        cell = random.choice(free_cells)
        pos = self.grid_to_world(cell[0], cell[1])
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=pos,
                                  color=color.rgb(255, 50, 50), shader=lit_with_shadows_shader)
        self.food_cell = cell

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def move(self):
        if self.game_over:
            return

        self.direction = self.next_direction
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        nx, ny = new_head
        if nx < 0 or nx >= GRID_SIZE or ny < 0 or ny >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake[1:]:
            self.end_game()
            return

        ate = (new_head == self.food_cell)

        if not ate:
            old_tail = self.snake[-1]
            tail_entity = self.snake_entities.pop()
            destroy(tail_entity)
            self.snake.pop()

        self.snake.insert(0, new_head)

        if ate:
            self.score += 10
            self.speed = max(MIN_SPEED, self.speed - SPEED_INCREMENT)
            score_text.text = f'Score: {self.score}'
            speed_text.text = f'Speed: {len(self.snake)}'
            self.create_body_segment(new_head)
            if self.food_entity:
                destroy(self.food_entity)
                self.food_entity = None
            self.spawn_food()
        else:
            self.create_body_segment(new_head)

        for i, entity in enumerate(self.snake_entities):
            if i < len(self.snake):
                entity.position = self.grid_to_world(self.snake[i][0], self.snake[i][1])

        if self.food_entity and self.food_entity.enabled:
            t = held_keys['w'] or held_keys['s'] or held_keys['a'] or held_keys['d']
            self.food_entity.rotation_y += time.dt * 90
            self.food_entity.y = 0.4 + abs(sin(time.time * 3)) * 0.2

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        for e in self.snake_entities:
            e.color = color.rgb(150, 50, 50)

game = SnakeGame()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.set_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.set_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.set_direction((1, 0))
    elif key == 'r':
        game.reset()

def update():
    if game.game_over:
        return
    game.move_timer += time.dt
    if game.move_timer >= game.speed:
        game.move_timer = 0
        game.move()

app.run()
