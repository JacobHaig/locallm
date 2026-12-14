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
DirectionalLight(y=20, shadows=True)

board_parent = Entity()
wall_parent = Entity()
snake_parent = Entity()
food_parent = Entity()

def create_board():
    for x in range(GRID_SIZE):
        for z in range(GRID_SIZE):
            color = color.gray if (x + z) % 2 == 0 else color.dark_gray
            Entity(
                model='cube',
                scale=(CELL_SIZE, 0.1, CELL_SIZE),
                position=(x * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2,
                          -0.05,
                          z * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2),
                color=color,
                parent=board_parent,
                shader=lit_with_shadows_shader
            )

def create_walls():
    wall_color = color.rgb(80, 80, 120)
    half = GRID_SIZE * CELL_SIZE / 2
    wall_h = 0.5
    for i in range(GRID_SIZE + 1):
        pos_along = i * CELL_SIZE - half
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + CELL_SIZE, wall_h, 0.3),
               position=(0, wall_h / 2, -half - 0.15), color=wall_color, parent=wall_parent,
               shader=lit_with_shadows_shader)
        Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + CELL_SIZE, wall_h, 0.3),
               position=(0, wall_h / 2, half + 0.15), color=wall_color, parent=wall_parent,
               shader=lit_with_shadows_shader)
        Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + CELL_SIZE),
               position=(-half - 0.15, wall_h / 2, 0), color=wall_color, parent=wall_parent,
               shader=lit_with_shadows_shader)
        Entity(model='cube', scale=(0.3, wall_h, GRID_SIZE * CELL_SIZE + CELL_SIZE),
               position=(half + 0.15, wall_h / 2, 0), color=wall_color, parent=wall_parent,
               shader=lit_with_shadows_shader)

def grid_to_world(gx, gz):
    wx = gx * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    wz = gz * CELL_SIZE - (GRID_SIZE * CELL_SIZE) / 2 + CELL_SIZE / 2
    return (wx, 0.35, wz)

class SnakeGame:
    def __init__(self):
        self.restart()

    def restart(self):
        for e in list(snake_parent.children):
            destroy(e)
        if self.food_entity:
            destroy(self.food_entity)
        if self.game_over_text:
            destroy(self.game_over_text)
        if self.final_score_text:
            destroy(self.final_score_text)

        self.game_over = False
        self.score = 0
        self.speed = BASE_SPEED
        self.move_timer = 0.0

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)

        self.snake_entities = []
        for i, (gx, gz) in enumerate(self.snake):
            c = color.green if i == 0 else color.rgb(30, 150, 30)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                       position=grid_to_world(gx, gz), color=c, parent=snake_parent,
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        self.food_entity = None
        self.spawn_food()
        self.update_score_display()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE) if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        pos = random.choice(free)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                                  position=grid_to_world(*pos), color=color.red, parent=food_parent,
                                  shader=lit_with_shadows_shader)
        self.food_pos = pos

    def update_score_display(self):
        score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.game_over_text = Text(text='GAME OVER', position=(0, 0.3, 0),
                                   scale=3, origin=(0, 0), color=color.red,
                                   font='Consolas', look_at=camera)
        self.final_score_text = Text(text=f'Final Score: {self.score}', position=(0, 0.15, 0),
                                     scale=2, origin=(0, 0), color=color.orange,
                                     font='Consolas', look_at=camera)

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        interval = 1.0 / self.speed
        if self.move_timer < interval:
            return
        self.move_timer -= interval

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if new_head == self.food_pos:
            self.score += 1
            self.speed = min(self.speed + SPEED_INCREMENT, MAX_SPEED)
            self.update_score_display()
            self.spawn_food()
            ate = True

        if not ate:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
                       color=color.rgb(30, 150, 30), parent=snake_parent,
                       shader=lit_with_shadows_shader)
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = grid_to_world(*self.snake[i])
                e.color = color.green if i == 0 else color.rgb(30, 150, 30)
                e.enabled = True
            else:
                e.enabled = False

        if self.food_entity:
            self.food_entity.position = grid_to_world(*self.food_pos)

create_board()
create_walls()

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')

game = SnakeGame()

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

def update(dt):
    game.update(dt)

app.run()
