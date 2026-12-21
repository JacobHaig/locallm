from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

app = Ursina()

GRID_SIZE = 20
CELL_SIZE = 1.0
BASE_SPEED = 0.25
SPEED_INCREMENT = 0.005
MIN_SPEED = 0.08

window.title = '3D Snake'
window.borderless = False
window.fullscreen = False
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 28, -18)
camera.rotation = (55, 0, 0)
DirectionalLight(y=20, rotation=(50, -30, 0), shadows=True)

floor = Entity(
    model='cube',
    scale=(GRID_SIZE * CELL_SIZE + 2, 0.1, GRID_SIZE * CELL_SIZE + 2),
    position=(0, -0.05, 0),
    color=color.from_hex('#2d5a27'),
    shader=lit_with_shadows_shader
)

grid_lines = Entity(parent=floor)
for i in range(GRID_SIZE + 1):
    pos = (i - GRID_SIZE // 2) * CELL_SIZE
    Entity(
        model='cube',
        scale=(0.02, 0.11, GRID_SIZE * CELL_SIZE + 2),
        position=(pos, 0, 0),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )
    Entity(
        model='cube',
        scale=(GRID_SIZE * CELL_SIZE + 2, 0.11, 0.02),
        position=(0, 0, pos),
        color=color.from_hex('#3a7a32'),
        parent=grid_lines
    )

wall_color = color.from_hex('#8B4513')
wall_height = 0.8
half = GRID_SIZE * CELL_SIZE / 2

walls = [
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
           position=(0, wall_height / 2, half + 0.25), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(GRID_SIZE * CELL_SIZE + 1, wall_height, 0.5),
           position=(0, wall_height / 2, -half - 0.25), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
           position=(half + 0.25, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
    Entity(model='cube', scale=(0.5, wall_height, GRID_SIZE * CELL_SIZE + 1),
           position=(-half - 0.25, wall_height / 2, 0), color=wall_color,
           shader=lit_with_shadows_shader),
]

score_text = Text(text='Score: 0', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                  scale=2, color=color.white, font='Consolas')
game_over_text = Text(text='', position=(0, 0), origin='center', scale=3,
                      color=color.red, font='Consolas', enabled=False)
restart_text = Text(text='Press R to restart', position=(0, -0.1), origin='center',
                    scale=1.8, color=color.yellow, font='Consolas', enabled=False)


def grid_to_world(gx, gz):
    wx = (gx - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    wz = (gz - GRID_SIZE // 2 + 0.5) * CELL_SIZE
    return wx, wz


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

        self.score = 0
        self.game_over = False
        self.move_timer = BASE_SPEED
        self.elapsed = 0.0

        mid = GRID_SIZE // 2
        self.snake = [(mid, mid), (mid, mid + 1), (mid, mid + 2)]
        self.direction = (0, -1)
        self.next_direction = (0, -1)

        self.direction_map = {
            'up': (0, -1),
            'down': (0, 1),
            'left': (-1, 0),
            'right': (1, 0),
        }

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            if i == 0:
                col = color.from_hex('#00cc00')
                scale = 0.9
            else:
                col = color.from_hex('#009900')
                scale = 0.85
            e = Entity(
                model='cube',
                scale=(scale, scale, scale),
                position=(wx, scale / 2, wz),
                color=col,
                shader=lit_with_shadows_shader
            )
            self.snake_entities.append(e)

        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        restart_text.enabled = False

        self.spawn_food()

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
        wx, wz = grid_to_world(*pos)
        self.food_pos = pos
        self.food_entity = Entity(
            model='cube',
            scale=(0.7, 0.7, 0.7),
            position=(wx, 0.35, wz),
            color=color.red,
            shader=lit_with_shadows_shader
        )

    def win(self):
        self.game_over = True
        game_over_text.text = 'YOU WIN!'
        game_over_text.color = color.gold
        game_over_text.enabled = True
        restart_text.enabled = True

    def change_direction(self, new_dir):
        opposite = (-self.direction[0], -self.direction[1])
        if new_dir != opposite:
            self.next_direction = new_dir

    def update(self, dt):
        if self.game_over:
            return

        if self.food_entity:
            self.food_entity.rotation_y += 90 * dt
            self.food_entity.y = 0.35 + 0.1 * sin(time.real_time * 3)

        self.elapsed += dt
        if self.elapsed < self.move_timer:
            return
        self.elapsed -= self.move_timer

        self.direction = self.next_direction
        head_x, head_z = self.snake[0]
        dx, dz = self.direction
        new_head = (head_x + dx, head_z + dz)

        nx, nz = new_head
        if nx < 0 or nx >= GRID_SIZE or nz < 0 or nz >= GRID_SIZE:
            self.end_game()
            return

        if new_head in self.snake[1:]:
            self.end_game()
            return

        self.snake.insert(0, new_head)
        ate = (new_head == self.food_pos)

        if not ate:
            old = self.snake.pop()
            if old in self.snake_entities:
                idx = self.snake.index(old) if old in self.snake else -1
                if idx >= 0 and idx < len(self.snake_entities):
                    destroy(self.snake_entities[idx])
                    self.snake_entities.pop(idx)
                else:
                    destroy(old)
                    if old in self.snake_entities:
                        self.snake_entities.remove(old)
        else:
            self.score += 10
            score_text.text = f'Score: {self.score}'
            self.spawn_food()
            self.move_timer = max(MIN_SPEED, BASE_SPEED - self.score * SPEED_INCREMENT)

        for i, (gx, gz) in enumerate(self.snake):
            wx, wz = grid_to_world(gx, gz)
            if i < len(self.snake_entities):
                e = self.snake_entities[i]
                e.animate_position((wx, e.scale_y / 2, wz), duration=0.05)
                if i == 0:
                    e.color = color.from_hex('#00ff00')
                else:
                    e.color = color.from_hex('#009900')

    def end_game(self):
        self.game_over = True
        game_over_text.text = 'GAME OVER'
        game_over_text.color = color.red
        game_over_text.enabled = True
        restart_text.enabled = True


game = SnakeGame()


def input(key):
    if game.game_over:
        if key == 'r':
            game.reset()
        return

    if key in ('up arrow', 'w'):
        game.change_direction(game.direction_map['up'])
    elif key in ('down arrow', 's'):
        game.change_direction(game.direction_map['down'])
    elif key in ('left arrow', 'a'):
        game.change_direction(game.direction_map['left'])
    elif key in ('right arrow', 'd'):
        game.change_direction(game.direction_map['right'])


def update(dt):
    game.update(dt)


app.run()
