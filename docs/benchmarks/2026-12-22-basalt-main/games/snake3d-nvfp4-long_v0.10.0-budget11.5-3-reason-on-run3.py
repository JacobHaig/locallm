from ursina import *
import random

GRID_SIZE = 20
BASE_INTERVAL = 0.22
MIN_INTERVAL = 0.07
SPEEDUP = 0.96

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -20)
camera.rotation = (52, 0, 0)

# Board
Entity(model='plane', scale=(GRID_SIZE, 1, GRID_SIZE),
       color=color.rgb(35, 90, 45), double_sided=True)

# Subtle checkerboard tiles
for x in range(GRID_SIZE):
    for y in range(GRID_SIZE):
        if (x + y) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1),
                   position=(x - GRID_SIZE / 2 + 0.5, 0.02, y - GRID_SIZE / 2 + 0.5),
                   color=color.rgb(45, 105, 55), shadow=False)

# Border walls
wall_color = color.rgb(90, 90, 90)
half = GRID_SIZE / 2
walls = [
    Entity(model='cube', scale=(GRID_SIZE + 1, 1, 0.5), position=(0, 0.5, -half - 0.25), color=wall_color),
    Entity(model='cube', scale=(GRID_SIZE + 1, 1, 0.5), position=(0, 0.5, half + 0.25), color=wall_color),
    Entity(model='cube', scale=(0.5, 1, GRID_SIZE + 1), position=(-half - 0.25, 0.5, 0), color=wall_color),
    Entity(model='cube', scale=(0.5, 1, GRID_SIZE + 1), position=(half + 0.25, 0.5, 0), color=wall_color),
]


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake_cells = []
        self.snake_objs = []
        self.food = Entity(model='cube', scale=0.9, y=0.5, color=color.red)
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.gameover_text = Text(text='', position=(0, 0.1), origin=(0, 0),
                                  scale=3, color=color.red)
        self.game_over = False
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        self.direction = Vec2(1, 0)
        self.restart()

    def cell_pos(self, cx, cy):
        return Vec3(cx - GRID_SIZE / 2 + 0.5, 0.5, cy - GRID_SIZE / 2 + 0.5)

    def restart(self):
        for e in self.snake_objs:
            destroy(e)
        self.snake_objs.clear()
        self.snake_cells = []
        start_x = GRID_SIZE // 2
        start_y = GRID_SIZE // 2
        for i in range(3):
            cx = start_x - i
            self.snake_cells.append((cx, start_y))
            obj = Entity(model='cube', scale=0.9, color=color.green)
            obj.position = self.cell_pos(cx, start_y)
            self.snake_objs.append(obj)
        self.snake_objs[0].color = color.lime
        self.direction = Vec2(1, 0)
        self.score = 0
        self.interval = BASE_INTERVAL
        self.timer = 0.0
        self.game_over = False
        self.gameover_text.text = ''
        self.score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in self.snake_cells]
        if not free:
            self.end_game(True)
            return
        self.food.position = self.cell_pos(*random.choice(free))

    def set_direction(self, new_dir):
        # ignore 180-degree turns
        if new_dir.x == -self.direction.x and new_dir.y == -self.direction.y:
            return
        self.direction = new_dir

    def end_game(self, won=False):
        self.game_over = True
        msg = 'You Win!' if won else 'Game Over'
        self.gameover_text.text = msg + '\nPress R to restart'

    def input(self, key):
        if key == 'r':
            self.restart()

    def handle_movement_input(self):
        if held_keys['right arrow'] or held_keys['d']:
            self.set_direction(Vec2(1, 0))
        elif held_keys['left arrow'] or held_keys['a']:
            self.set_direction(Vec2(-1, 0))
        elif held_keys['up arrow'] or held_keys['w']:
            self.set_direction(Vec2(0, 1))
        elif held_keys['down arrow'] or held_keys['s']:
            self.set_direction(Vec2(0, -1))

    def step(self):
        head = self.snake_cells[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.y))

        # wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.end_game()
            return

        growing = new_head == (round(self.food.position.x), round(self.food.position.z)) \
            and abs(self.food.position.x - (new_head[0] - GRID_SIZE / 2 + 0.5)) < 0.1 \
            and abs(self.food.position.z - (new_head[1] - GRID_SIZE / 2 + 0.5)) < 0.1

        # self collision (tail cell is freed if not growing)
        cells_to_check = self.snake_cells[:-1] if not growing else self.snake_cells
        if new_head in cells_to_check:
            self.end_game()
            return

        # move snake
        self.snake_cells.insert(0, new_head)
        if growing:
            obj = Entity(model='cube', scale=0.9, color=color.green)
            obj.position = self.cell_pos(*new_head)
            self.snake_objs.insert(0, obj)
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval * SPEEDUP)
            self.score_text.text = 'Score: %d' % self.score
            self.spawn_food()
        else:
            self.snake_cells.pop()
            tail = self.snake_objs.pop()
            destroy(tail)

        # update visuals (head brightest)
        for i, obj in enumerate(self.snake_objs):
            obj.position = self.cell_pos(*self.snake_cells[i])
            obj.color = color.lime if i == 0 else color.green

    def update(self):
        self.handle_movement_input()
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()


game = Game()
app.run()
