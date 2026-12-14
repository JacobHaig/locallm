from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
INITIAL_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE, 0.1, GRID_SIZE * CELL_SIZE),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_line_color = color.from_hex('#3a7a32')
for i in range(GRID_SIZE + 1):
    pos = -GRID_SIZE * CELL_SIZE / 2 + i * CELL_SIZE
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE, 0.02, 0.03),
           position=(0, 0.01, pos), color=grid_line_color)
    Entity(model='cube', scale=(0.03, 0.02, GRID_SIZE * CELL_SIZE),
           position=(pos, 0.01, 0), color=grid_line_color)

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, half + 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 0.4, wall_height, 0.3),
           position=(0, wall_height / 2, -half - 0.15), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(half + 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.3, wall_height, GRID_SIZE * CELL_SIZE + 0.4),
           position=(-half - 0.15, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=1.5, color=color.white)
game_over_text = Text(text='', position=(0, 0), origin=(0.5, 0.5),
                      scale=2, color=color.red, enabled=False)
speed_text = Text(text='', position=(-0.85, 0.38), origin=(-0.5, 0.5),
                  scale=1.0, color=color.yellow)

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

        game_over_text.enabled = False
        score_text.text = 'Score: 0'
        speed_text.text = ''

        head = Entity(
            model='cube', scale=(CELL_SIZE * 0.9, CELL_SIZE * 0.7, CELL_SIZE * 0.9),
            position=self.grid_to_world(self.snake[0]),
            color=color.from_hex('#00cc44'),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(head)

        neck = Entity(
            model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
            position=self.grid_to_world(self.snake[0]),
            color=color.from_hex('#00aa33'),
            shader=lit_with_shadows_shader
        )
        self.snake_entities.append(neck)

        self.spawn_food()

    def grid_to_world(self, cell):
        x = (cell[0] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        z = (cell[1] - GRID_SIZE / 2 + 0.5) * CELL_SIZE
        return (x, CELL_SIZE * 0.35, z)

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in occupied]
        if free:
            pos = random.choice(free)
            if self.food_entity:
                destroy(self.food_entity)
            self.food_entity = Entity(
                model='cube', scale=(CELL_SIZE * 0.7, CELL_SIZE * 0.7, CELL_SIZE * 0.7),
                position=self.grid_to_world(pos),
                color=color.red,
                shader=lit_with_shadows_shader
            )
            self.food_pos = pos

    def set_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = CELL_SIZE * 0.35 + 0.1 * abs(sin(time.real_time * 3))

        self.move_timer += dt
        if self.move_timer >= self.speed:
            self.move_timer = 0
            self.step()

    def step(self):
        self.direction = self.next_direction
        head = self.snake[0]
        new_head = (head[0] + self.direction[0], head[1] + self.direction[1])

        if (new_head[0] < 0 or new_head[0] >= GRID_SIZE or
                new_head[1] < 0 or new_head[1] >= GRID_SIZE):
            self.end_game()
            return

        if new_head in self.snake:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        ate = False
        if hasattr(self, 'food_pos') and new_head == self.food_pos:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            ate = True
            self.speed = max(MIN_SPEED, INITIAL_SPEED - self.score * SPEED_INCREMENT)
            speed_text.text = f'Speed: {len(self.snake)}'
            self.spawn_food()

        if not ate:
            removed = self.snake.pop()
            if len(self.snake_entities) < 2:
                e = Entity(
                    model='cube', scale=(CELL_SIZE * 0.8, CELL_SIZE * 0.6, CELL_SIZE * 0.8),
                    position=self.grid_to_world(removed),
                    color=color.from_hex('#00aa33'),
                    shader=lit_with_shadows_shader
                )
                self.snake_entities.append(e)

        for i, seg in enumerate(self.snake):
            if i < len(self.snake_entities):
                target = Vec3(self.grid_to_world(seg))
                self.snake_entities[i].x = lerp(self.snake_entities[i].x, target.x, 15 * dt)
                self.snake_entities[i].y = lerp(self.snake_entities[i].y, target.y, 15 * dt)
                self.snake_entities[i].z = lerp(self.snake_entities[i].z, target.z, 15 * dt)

        if len(self.snake_entities) >= 2:
            head_pos = Vec3(self.snake_entities[0].position)
            neck_pos = Vec3(self.snake_entities[1].position)
            diff = head_pos - neck_pos
            if diff.length() > 0.01:
                angle = atan2(diff.x, diff.z) * 180 / pi
                self.snake_entities[0].rotation_y = angle

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER\nPress R to restart'
        game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.from_hex('#ff4444')


game = SnakeGame()

def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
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
