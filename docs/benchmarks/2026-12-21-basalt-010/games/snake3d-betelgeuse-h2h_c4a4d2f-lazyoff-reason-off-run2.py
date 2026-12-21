from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SNAKE_COLOR = color.green
FOOD_COLOR = color.red
BODY_COLOR = color.lime
HEAD_COLOR = color.dark_green
WALL_COLOR = color.gray
BG_COLOR = color.rgb(34, 40, 49)

window.color = BG_COLOR
window.title = '3D Snake'

camera.position = (10, 22, 22)
camera.rotation = (48, 0, 0)
camera.fov = 50

ground = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
                position=(0, -0.05, 0), texture='white_cube', texture_scale=(GRID_SIZE, GRID_SIZE),
                color=color.rgb(60, 70, 80), collider='box')

grid_lines = Entity(parent=ground)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='plane', scale=(0.03, 1, GRID_SIZE * CELL_SIZE), position=(pos, 0.01, 0),
           color=color.rgb(80, 90, 100), parent=grid_lines)
    Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, 0.03), position=(0, 0.01, pos),
           color=color.rgb(80, 90, 100), parent=grid_lines)

wall_thickness = 0.3
wall_height = 1.0
for x, z, sx, sz in [
    (0, -GRID_SIZE // 2 * CELL_SIZE - wall_thickness / 2, GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_thickness),
    (0, GRID_SIZE // 2 * CELL_SIZE + wall_thickness / 2, GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_thickness),
    (-GRID_SIZE // 2 * CELL_SIZE - wall_thickness / 2, 0, wall_thickness, GRID_SIZE * CELL_SIZE),
    (GRID_SIZE // 2 * CELL_SIZE + wall_thickness / 2, 0, wall_thickness, GRID_SIZE * CELL_SIZE),
]:
    Entity(model='cube', scale=(sx, wall_height, sz), position=(x, wall_height / 2, z),
           color=WALL_COLOR, collider='box')

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white, origin=(-0.5, 0.5))
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0.5, 0.5))
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.white, origin=(0.5, 0.5))

direction_map = {
    'up': Vec3(0, 0, -1),
    'down': Vec3(0, 0, 1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

key_direction = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        self.game_over = False
        self.score = 0
        self.base_speed = 0.2
        self.move_timer = 0
        self.direction = 'right'
        self.next_direction = 'right'

        start_x = 0
        start_z = 0
        self.snake = [(start_x, start_z), (start_x - 1, start_z), (start_x - 2, start_z)]

        self.snake_entities = []
        for i, (x, z) in enumerate(self.snake):
            wx, wz = self.grid_to_world(x, z)
            if i == 0:
                ent = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=(wx, 0.45, wz),
                             color=HEAD_COLOR, texture='white_cube')
            else:
                ent = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(wx, 0.42, wz),
                             color=BODY_COLOR, texture='white_cube')
            self.snake_entities.append(ent)

        self.food = None
        self.food_entity = None
        self.spawn_food()

        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'
        game_over_text.text = ''
        restart_text.text = ''

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return wx, wz

    def spawn_food(self):
        occupied = set(self.snake)
        free = []
        for x in range(-GRID_SIZE // 2, GRID_SIZE // 2):
            for z in range(-GRID_SIZE // 2, GRID_SIZE // 2):
                if (x, z) not in occupied:
                    free.append((x, z))
        if not free:
            self.win()
            return
        pos = random.choice(free)
        self.food = pos
        wx, wz = self.grid_to_world(*pos)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7), position=(wx, 0.5, wz),
                                  color=FOOD_COLOR, texture='white_cube')
        self.food_entity.rotation_speed = 90

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        restart_text.text = 'Press R to restart'

    def get_speed(self):
        speed = self.base_speed - self.score * 0.008
        return max(speed, 0.06)

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.5 + 0.15 * sin(time.real_time * 3)

        self.move_timer += dt
        speed = self.get_speed()

        if self.move_timer >= speed:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = direction_map[self.direction].x, direction_map[self.direction].z
        new_x = head_x + int(dx)
        new_z = head_z + int(dz)

        half = GRID_SIZE // 2
        if new_x < -half or new_x >= half or new_z < -half or new_z >= half:
            self.die()
            return

        if (new_x, new_z) in self.snake:
            self.die()
            return

        self.snake.insert(0, (new_x, new_z))

        ate = False
        if self.food and (new_x, new_z) == self.food:
            self.score += 1
            ate = True
            score_text.text = f'Score: {self.score}'
            speed_level = int((self.base_speed - self.get_speed()) / 0.008) + 1
            speed_text.text = f'Speed: {speed_level}'

        if not ate:
            self.snake.pop()

        while len(self.snake_entities) < len(self.snake):
            ent = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=(0, -10, 0),
                         color=BODY_COLOR, texture='white_cube')
            self.snake_entities.append(ent)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            ent = self.snake_entities[i]
            if i == 0:
                ent.position = (wx, 0.45, wz)
                ent.scale = (0.9, 0.9, 0.9)
                ent.color = HEAD_COLOR
            else:
                ent.position = (wx, 0.42, wz)
                ent.scale = (0.85, 0.85, 0.85)
                t = i / max(len(self.snake) - 1, 1)
                r = int(50 + 100 * (1 - t))
                g = int(180 + 75 * (1 - t))
                b = int(50 + 50 * (1 - t))
                ent.color = color.rgb(r, g, b)

        if ate:
            self.spawn_food()

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER!'
        restart_text.text = 'Press R to restart'
        for ent in self.snake_entities:
            ent.color = color.rgb(200, 50, 50)


game = SnakeGame()


def input(key):
    if key in key_direction:
        new_dir = key_direction[key]
        opposite = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}
        if new_dir != opposite.get(game.direction, ''):
            game.next_direction = new_dir
    if key == 'r':
        for ent in game.snake_entities:
            destroy(ent)
        if game.food_entity:
            destroy(game.food_entity)
        game.reset()


def update():
    game.update(time.dt)


app.run()
