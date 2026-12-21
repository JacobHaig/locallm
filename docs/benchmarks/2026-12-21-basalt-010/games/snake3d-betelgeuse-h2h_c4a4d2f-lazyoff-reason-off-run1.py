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
camera.rotation = (50, 0, 0)

ground = Entity(model='plane', scale=(GRID_SIZE * CELL_SIZE, 1, GRID_SIZE * CELL_SIZE),
               position=(0, -0.05, 0), color=color.rgb(60, 70, 80), texture='white_cube',
               texture_scale=(GRID_SIZE, GRID_SIZE))

grid_lines = Entity(parent=ground)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.01, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=color.rgb(80, 90, 100), parent=grid_lines)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.01, 0.02),
           position=(0, 0.01, pos), color=color.rgb(80, 90, 100), parent=grid_lines)

wall_thickness = 0.3
wall_height = 1.0
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=WALL_COLOR),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=WALL_COLOR),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=WALL_COLOR),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white,
                  font='Consolas')
speed_text = Text(text='Speed: 1', position=(-0.85, 0.38), scale=1.5, color=color.yellow,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red, origin=(0, 0),
                      font='Consolas')
restart_text = Text(text='', position=(0, -0.1), scale=2, color=color.white, origin=(0, 0),
                    font='Consolas')

directions = {
    'up': Vec3(0, 0, -1),
    'down': Vec3(0, 0, 1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

key_map = {
    'w': 'up', 'up arrow': 'up',
    's': 'down', 'down arrow': 'down',
    'a': 'left', 'left arrow': 'left',
    'd': 'right', 'right arrow': 'right',
}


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

        self.snake = []
        start_x = GRID_SIZE // 2
        start_z = GRID_SIZE // 2
        self.snake.append((start_x, start_z))
        self.snake.append((start_x - 1, start_z))
        self.snake.append((start_x - 2, start_z))

        self.direction = directions['right']
        self.next_direction = directions['right']
        self.score = 0
        self.game_over = False
        self.base_speed = 0.2
        self.move_timer = 0
        self.speed_level = 1

        game_over_text.text = ''
        restart_text.text = ''
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: 1'

        self.build_snake_visuals()
        self.spawn_food()

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
        return Vec3(wx, 0.5, wz)

    def build_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            pos = self.grid_to_world(gx, gz)
            if i == 0:
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9), position=pos,
                           color=HEAD_COLOR, texture='white_cube')
            else:
                e = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=pos,
                           color=BODY_COLOR, texture='white_cube')
            self.snake_entities.append(e)

    def spawn_food(self):
        occupied = set(self.snake)
        free_cells = []
        for x in range(GRID_SIZE):
            for z in range(GRID_SIZE):
                if (x, z) not in occupied:
                    free_cells.append((x, z))
        if not free_cells:
            self.trigger_game_over()
            return
        pos = random.choice(free_cells)
        self.food_pos = pos
        world_pos = self.grid_to_world(*pos)
        if self.food_entity:
            destroy(self.food_entity)
        self.food_entity = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                                  position=(world_pos.x, 0.6, world_pos.z),
                                  color=FOOD_COLOR, texture='white_cube')
        self.food_entity.rotation_y = 45

    def get_speed(self):
        return max(0.05, self.base_speed - (self.speed_level - 1) * 0.015)

    def set_direction(self, dir_name):
        if self.game_over:
            return
        new_dir = directions[dir_name]
        opposite = self.direction * -1
        if new_dir != opposite:
            self.next_direction = new_dir

    def trigger_game_over(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        restart_text.text = 'Press R to restart'
        for e in self.snake_entities:
            e.color = color.red

    def update_snake_visuals(self):
        for i, (gx, gz) in enumerate(self.snake):
            if i < len(self.snake_entities):
                pos = self.grid_to_world(gx, gz)
                self.snake_entities[i].position = pos

    def add_segment_visual(self):
        gx, gz = self.snake[-1]
        pos = self.grid_to_world(gx, gz)
        e = Entity(model='cube', scale=(0.85, 0.85, 0.85), position=pos,
                   color=BODY_COLOR, texture='white_cube')
        self.snake_entities.append(e)

    def step(self):
        if self.game_over:
            return

        self.direction = self.next_direction

        head_x, head_z = self.snake[0]
        new_x = head_x + int(self.direction.x)
        new_z = head_z + int(self.direction.z)

        # Wall collision
        if new_x < 0 or new_x >= GRID_SIZE or new_z < 0 or new_z >= GRID_SIZE:
            self.trigger_game_over()
            return

        # Self collision
        if (new_x, new_z) in self.snake:
            self.trigger_game_over()
            return

        # Move snake
        self.snake.insert(0, (new_x, new_z))

        # Check food
        if (new_x, new_z) == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.speed_level = self.score // 50 + 1
            speed_text.text = f'Speed: {self.speed_level}'
            self.add_segment_visual()
            self.spawn_food()
        else:
            self.snake.pop()

        self.update_snake_visuals()

    def update(self, dt):
        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.6 + 0.1 * sin(time.real_time * 3)

        if self.game_over:
            return

        self.move_timer += dt
        speed = self.get_speed()
        if self.move_timer >= speed:
            self.move_timer = 0
            self.step()


game = SnakeGame()


def input(key):
    if key in key_map:
        game.set_direction(key_map[key])
    if key == 'r':
        game.reset()


def update():
    game.update(time.dt)


app.run()
