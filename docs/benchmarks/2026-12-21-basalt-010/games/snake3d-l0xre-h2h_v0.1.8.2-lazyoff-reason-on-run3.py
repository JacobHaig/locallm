from ursina import *
import random

GRID = 20


def cell_pos(cell):
    return Vec3(cell[0] - GRID / 2 + 0.5, 0.5, cell[1] - GRID / 2 + 0.5)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               origin=(-0.5, 0.5), scale=2, color=color.white)
        self.speed_text = Text(text='', position=(-0.85, 0.38),
                               origin=(-0.5, 0.5), scale=1.5, color=color.light_gray)
        self.game_over_text = Text(text='GAME OVER\nPress R to restart',
                                   origin=(0, 0), scale=3, color=color.red, enabled=False)
        self.new_game()

    def build_board(self):
        # floor
        Floor = Entity(model='plane', scale=(GRID, 1, GRID), y=0,
                       color=color.from_hex('#2e5d34'), texture='white_cube',
                       texture_scale=(GRID, GRID), collider='box')
        # checker cells
        for x in range(GRID):
            for z in range(GRID):
                if (x + z) % 2 == 0:
                    Entity(model='plane', scale=(1, 1, 1),
                           position=(x - GRID / 2 + 0.5, 0.01, z - GRID / 2 + 0.5),
                           color=color.from_hex('#357a3e'))
        # walls
        wall_color = color.gray
        t = 0.5
        h = 1.0
        Entity(model='cube', scale=(GRID + t, h, t), y=h / 2,
               z=GRID / 2 + t / 2, color=wall_color, collider='box')
        Entity(model='cube', scale=(GRID + t, h, t), y=h / 2,
               z=-GRID / 2 - t / 2, color=wall_color, collider='box')
        Entity(model='cube', scale=(t, h, GRID + t), y=h / 2,
               x=GRID / 2 + t / 2, color=wall_color, collider='box')
        Entity(model='cube', scale=(t, h, GRID + t), y=h / 2,
               x=-GRID / 2 - t / 2, color=wall_color, collider='box')

    def new_game(self):
        # clear old snake and food
        for e in getattr(self, 'snake_entities', []):
            destroy(e)
        if getattr(self, 'food', None):
            destroy(self.food)
        self.snake_entities = []
        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = Vec3(1, 0)
        self.queued_direction = Vec3(1, 0)
        self.score = 0
        self.step_interval = 0.25
        self.timer = 0.0
        self.game_over = False
        self.game_over_text.enabled = False
        self.update_score_text()
        for cell in self.snake:
            col = color.green if cell == self.snake[0] else color.lime
            e = Entity(model='cube', scale=0.95, color=col, position=cell_pos(cell))
            self.snake_entities.append(e)
        self.spawn_food()

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'
        speed_pct = int((0.25 - self.step_interval) / 0.17 * 100)
        self.speed_text.text = f'Speed +{max(speed_pct, 0)}%'

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        cell = random.choice(free)
        self.food_cell = cell
        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=cell_pos(cell),
                           animation='spin')

    def input(self, key):
        if self.game_over:
            if key == 'r':
                self.new_game()
            return
        dirs = {
            'up': Vec3(0, 1), 'w': Vec3(0, 1),
            'down': Vec3(0, -1), 's': Vec3(0, -1),
            'left': Vec3(-1, 0), 'a': Vec3(-1, 0),
            'right': Vec3(1, 0), 'd': Vec3(1, 0),
        }
        if key in dirs:
            new_dir = dirs[key]
            # disallow direct reversal
            if new_dir != -self.direction:
                self.queued_direction = new_dir

    def end_game(self):
        self.game_over = True
        self.game_over_text.enabled = True
        for e in self.snake_entities:
            e.color = color.red

    def step(self):
        self.direction = self.queued_direction
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x),
                    head[1] + int(self.direction.y))
        hx, hz = new_head
        # wall collision
        if hx < 0 or hx >= GRID or hz < 0 or hz >= GRID:
            self.end_game()
            return
        eating = (new_head == self.food_cell)
        # self collision (tail cell is fine if not eating because it moves away)
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.end_game()
            return
        # move
        self.snake.insert(0, new_head)
        if eating:
            self.score += 1
            self.step_interval = max(0.08, self.step_interval - 0.006)
            self.update_score_text()
            grow = Entity(model='cube', scale=0.95, color=color.lime,
                          position=cell_pos(self.snake[-2] if len(self.snake) > 1 else new_head))
            self.snake_entities.append(grow)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            tail = self.snake.pop()
            destroy(self.snake_entities.pop())
        # update positions and colors
        self.snake_entities[0].position = cell_pos(self.snake[0])
        self.snake_entities[0].color = color.green
        for i, e in enumerate(self.snake_entities[1:], start=1):
            e.position = cell_pos(self.snake[i])
        if self.food:
            self.food.position = cell_pos(self.food_cell)

    def update(self):
        if self.game_over:
            return
        self.timer += time.dt
        if self.timer >= self.step_interval:
            self.timer -= self.step_interval
            self.step()


app = Ursina()
window.title = '3D Snake'
EditorCamera()  # placeholder removed below
EditorCamera.enabled = False
destroy(Application.editor_camera)

camera.position = (0, 22, -20)
camera.rotation = (50, 0, 0)

game = Game()

app.run()
