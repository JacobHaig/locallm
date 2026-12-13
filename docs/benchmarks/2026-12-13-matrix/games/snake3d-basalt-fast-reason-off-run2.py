from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.lime
FOOD_COLOR = color.red
WALL_COLOR = color.gray
BG_COLOR = color.rgb(30, 30, 50)

window.color = BG_COLOR
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 22, -18)
camera.rotation = (45, 0, 0)

board = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.05, 0), color=color.rgb(40, 80, 40), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = []
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.03),
           position=(0, 0.01, pos), color=color.rgb(60, 100, 60))
    Entity(model='plane', scale=(0.03, 1, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(60, 100, 60))

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = []
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR))
walls.append(Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
                    position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR))
walls.append(Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
                    position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR))

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, anchor='center', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=2, color=color.yellow,
                    anchor='center', enabled=False)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return (wx, 0.5, wz)


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.game_over = False
        self.score = 0
        self.base_speed = 0.12
        self.move_interval = self.base_speed
        self.timer = 0

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.grow_pending = 0

        self.snake_entities = []
        for i, (gx, gz) in enumerate(self.snake):
            c = color.lime if i == 0 else color.rgb(0, 180, 0)
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=grid_to_world(gx, gz), color=c)
            self.snake_entities.append(e)

        self.food_entity = None
        self.spawn_food()

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.trigger_game_over()
            return
        pos = random.choice(free)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.8, CELL_SIZE * 0.8),
                                  position=grid_to_world(*pos), color=FOOD_COLOR)
        self.food_pos = pos

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
        for e in self.snake_entities:
            e.color = color.rgb(150, 50, 50)

    def update(self, dt):
        if self.game_over:
            return

        self.timer += dt
        if self.timer < self.move_interval:
            return
        self.timer = 0

        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        new_x = head_x + self.direction[0]
        new_z = head_z + self.direction[1]

        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.trigger_game_over()
            return

        new_head = (new_x, new_z)
        if new_head in self.snake:
            self.trigger_game_over()
            return

        self.snake.insert(0, new_head)

        ate = False
        if new_head == self.food_pos:
            ate = True
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
            self.move_interval = max(0.04, self.base_speed - self.score * 0.002)

        if not ate:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            e = Entity(model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                       position=(0, 0.5, 0), color=color.rgb(0, 180, 0))
            self.snake_entities.append(e)

        for i, e in enumerate(self.snake_entities):
            if i < len(self.snake):
                e.position = grid_to_world(*self.snake[i])
                e.enabled = True
                if i == 0:
                    e.color = color.lime
                else:
                    e.color = color.rgb(0, 180, 0)
            else:
                e.enabled = False

        if self.food_entity:
            self.food_entity.y = 0.5 + abs(sin(time.real_time * 3)) * 0.2


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            for e in game.snake_entities:
                destroy(e)
            if game.food_entity:
                destroy(game.food_entity)
            game.snake_entities.clear()
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.change_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.change_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.change_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.change_direction((1, 0))


def update():
    game.update(time.dt)


app.run()
