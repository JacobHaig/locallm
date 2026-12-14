from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
SPEED_START = 0.25
SPEED_MIN = 0.08
SPEED_INCREMENT = 0.005

camera.position = (0, 22, -18)
camera.rotation = (55, 0, 0)
camera.fov = 60

DirectionalLight(y=20, shadows=True, rotation=(50, -30, 0))
AmbientLight(intensity=0.4)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.rgb(34, 120, 34),
    shader=lit_with_shadows_shader,
    receive_shadows=True
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.03, 0.12, GRID_SIZE * CELL_SIZE),
        position=(pos, 0.01, 0),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE, 0.12, 0.03),
        position=(0, 0.01, pos),
        color=color.rgb(50, 140, 50),
        parent=grid_lines
    )

wall_color = color.rgb(100, 60, 30)
wall_height = 0.6
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader, collider='box'),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, origin=(-0.5, 0.5))
game_over_text = Text(text='', position=(0, 0), scale=2.5,
                      color=color.red, origin=(0, 0), enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), scale=1.5,
                    color=color.yellow, origin=(0, 0), enabled=False)
speed_text = Text(text='', position=(0.85, 0.45), scale=1.2,
                  color=color.light_gray, origin=(1, 0))


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE / 2 + 0.5) * CELL_SIZE
    return Vec3(wx, 0.4, wz)


class SnakeGame:
    def __init__(self):
        self.reset()

    def reset(self):
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)

        self.snake = [(10, 10), (10, 11), (10, 12)]
        self.direction = (0, -1)
        self.next_direction = (0, -1)
        self.score = 0
        self.game_over = False
        self.speed = SPEED_START
        self.move_timer = 0.0
        self.snake_entities = []
        self.growing = False

        head_pos = grid_to_world(*self.snake[0])
        head = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=head_pos, color=color.rgb(0, 200, 0),
            shader=lit_with_shadows_shader, collider='box'
        )
        self.snake_entities.append(head)

        for i in range(1, len(self.snake)):
            pos = grid_to_world(*self.snake[i])
            shade = max(80, 200 - i * 8)
            seg = Entity(
                model='cube', scale=(CELL_SIZE * 0.85, CELL_SIZE * 0.6, CELL_SIZE * 0.85),
                position=pos, color=color.rgb(0, shade, 0),
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(seg)

        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = ''
        game_over_text.enabled = False
        restart_text.enabled = False

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID_SIZE) for z in range(GRID_SIZE)
                if (x, z) not in occupied]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        if hasattr(self, 'food_entity'):
            destroy(self.food_entity)
        pos = grid_to_world(*self.food_pos)
        self.food_entity = Entity(
            model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
            position=(pos.x, 0.5, pos.z), color=color.red,
            shader=lit_with_shadows_shader
        )
        self.food_entity.rotation_y = 45

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.enabled = True
        restart_text.enabled = True

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer < self.speed:
            return
        self.move_timer = 0.0

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.die()
            return

        if new_head in self.snake:
            self.die()
            return

        self.snake.insert(0, new_head)

        ate = new_head == self.food_pos
        if ate:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.speed = max(SPEED_MIN, SPEED_START - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(speed_text.text) and ""}'
            speed_text.text = f'Speed: {1.0/self.speed:.1f} steps/s'
            self.spawn_food()
        else:
            old = self.snake.pop()
            if self.snake_entities:
                old_entity = self.snake_entities.pop()
                destroy(old_entity)

        for i, entity in enumerate(self.snake_entities):
            pos = grid_to_world(*self.snake[i])
            entity.x = pos.x
            entity.z = pos.z

        if self.food_entity and not ate:
            self.food_entity.rotation_y += 90 * dt / self.speed if self.speed > 0 else 0

    def die(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.enabled = True
        restart_text.enabled = True
        for e in self.snake_entities:
            e.color = color.rgb(180, 40, 40)


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.change_direction((-1, 0))
    elif key in ('down arrow', 's'):
        game.change_direction((1, 0))
    elif key in ('left arrow', 'a'):
        game.change_direction((0, -1))
    elif key in ('right arrow', 'd'):
        game.change_direction((0, 1))


def update(dt):
    game.update(dt)


app.run()
