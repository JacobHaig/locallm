from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 5.0
SPEED_INCREMENT = 0.15
MAX_SPEED = 15.0

wall_color = color.rgb(80, 80, 80)
floor_color = color.rgb(34, 120, 34)
snake_head_color = color.rgb(0, 200, 0)
snake_body_color = color.rgb(0, 160, 0)
food_color = color.rgb(220, 40, 40)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    y=-0.05,
    color=floor_color,
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_line_color = color.rgb(50, 140, 50)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE / 2) * CELL_SIZE
    Entity(model='cube', scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE),
           position=(pos, -0.04, 0), color=grid_line_color)
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.11, 0.02),
           position=(0, -0.04, pos), color=grid_line_color)

wall_thickness = 0.3
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, -half - wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + wall_thickness * 2, wall_height, wall_thickness),
           position=(0, wall_height / 2, half + wall_thickness / 2), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(-half - wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(wall_thickness, wall_height, GRID_SIZE * CELL_SIZE),
           position=(half + wall_thickness / 2, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
]

camera.position = (0, 22, 18)
camera.look_at(Vec3(0, 0, 0))
DirectionalLight(y=10, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5, color=color.white,
                  font='Consolas')
game_over_text = Text(text='', position=(0, 0), scale=2, color=color.red, origin=(0, 0),
                      enabled=False, font='Consolas')
restart_text = Text(text='', position=(0, -0.15), scale=1.2, color=color.white, origin=(0, 0),
                    enabled=False, font='Consolas')
speed_text = Text(text='', position=(-0.85, 0.38), scale=1.0, color=color.yellow,
                  font='Consolas')

directions = {
    'up': Vec3(0, 0, -1),
    'down': Vec3(0, 0, 1),
    'left': Vec3(-1, 0, 0),
    'right': Vec3(1, 0, 0),
}

opposite = {
    'up': 'down',
    'down': 'up',
    'left': 'right',
    'right': 'left',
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
        self.init()

    def init(self):
        self.clear()
        self.score = 0
        self.game_over = False
        self.speed = BASE_SPEED
        self.move_timer = 0.0

        center = GRID_SIZE // 2
        self.snake = [(center, center), (center - 1, center), (center - 2, center)]
        self.direction = 'right'
        self.next_direction = 'right'

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = self.grid_to_world(gx, gz)
            c = snake_head_color if i == 0 else snake_body_color
            e = Entity(
                model='cube',
                scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
                position=(wx, CELL_SIZE * 0.45, wz),
                color=c,
                shader=lit_with_shadows_shader,
                collider='box'
            )
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score()
        self.update_speed_display()
        game_over_text.enabled = False
        restart_text.enabled = False

    def clear(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

    def grid_to_world(self, gx, gz):
        wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return wx, wz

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
        wx, wz = self.grid_to_world(pos[0], pos[1])
        self.food_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(wx, CELL_SIZE * 0.35, wz),
            color=food_color,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.food_pos = pos

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True

    def update_score(self):
        score_text.text = f'Score: {self.score}'

    def update_speed_display(self):
        speed_text.text = f'Speed: {self.speed:.1f}'

    def set_direction(self, new_dir):
        if new_dir != opposite.get(self.direction):
            self.next_direction = new_dir

    def update(self, time_elapsed):
        if self.game_over:
            return

        self.move_timer += time_elapsed
        interval = 1.0 / self.speed

        if self.move_timer >= interval:
            self.move_timer -= interval
            self.step()

        if self.food_entity:
            self.food_entity.rotation_y += time_elapsed * 90
            self.food_entity.y = CELL_SIZE * 0.35 + sin(time.time() * 3) * 0.1

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        d = directions[self.direction]
        new_head = (head[0] + int(d.x), head[1] + int(d.z))

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.die()
            return

        if new_head in self.snake:
            self.die()
            return

        self.snake.insert(0, new_head)

        ate = (new_head == self.food_pos)

        if not ate:
            tail = self.snake.pop()
            if self.snake_entities:
                tail_entity = self.snake_entities.pop()
                destroy(tail_entity)

        wx, wz = self.grid_to_world(new_head[0], new_head[1])
        head_entity = Entity(
            model='cube',
            scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.9, CELL_SIZE * 0.9),
            position=(wx, CELL_SIZE * 0.45, wz),
            color=snake_head_color,
            shader=lit_with_shadows_shader,
            collider='box'
        )
        self.snake_entities.insert(0, head_entity)

        if len(self.snake_entities) > 1:
            self.snake_entities[-1].color = snake_body_color

        if ate:
            self.score += 10
            self.update_score()

            if self.speed < MAX_SPEED:
                self.speed = min(MAX_SPEED, self.speed + SPEED_INCREMENT)
                self.update_speed_display()

            destroy(self.food_entity)
            self.food_entity = None
            self.spawn_food()

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.text = 'Press R to restart'
        restart_text.enabled = True


game = SnakeGame()


def input(key):
    if key in key_map:
        game.set_direction(key_map[key])
    if key == 'r':
        game.init()


app.run()
