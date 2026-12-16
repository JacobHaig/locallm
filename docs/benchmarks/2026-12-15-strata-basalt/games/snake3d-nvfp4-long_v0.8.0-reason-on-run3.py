from ursina import *
import random

GRID = 20
HALF = GRID / 2


def cell_pos(i, j):
    return Vec3(i - HALF + 0.5, 0.5, j - HALF + 0.5)


app = Ursina()
window.exit_button.visible = False
window.fps_counter.enabled = False
window.color = color.rgb(20, 20, 30)

# --- Board ---
board = Entity(model='plane', scale=(GRID, 1, GRID), y=0,
               color=color.rgb(46, 110, 46))

# checker pattern for readability
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='plane', position=cell_pos(i, j) + Vec3(0, -0.49, 0),
                   scale=(1, 1, 1), color=color.rgb(56, 125, 56))

# walls
wall_col = color.rgb(120, 85, 55)
Entity(model='cube', position=(0, 0.5, -HALF - 0.25), scale=(GRID + 1, 1, 0.5), color=wall_col)
Entity(model='cube', position=(0, 0.5, HALF + 0.25), scale=(GRID + 1, 1, 0.5), color=wall_col)
Entity(model='cube', position=(-HALF - 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_col)
Entity(model='cube', position=(HALF + 0.25, 0.5, 0), scale=(0.5, 1, GRID + 1), color=wall_col)

# --- Camera & light ---
camera.position = (0, 24, -20)
camera.look_at(Vec3(0, 0, 0))
DirectionalLight(y=15, rotation=(50, -30, 0), shadows=True)

# --- UI ---
score_text = Text(text='Score: 0', parent=camera.ui, position=(-0.85, 0.43),
                  scale=1.6, color=color.white)
message_text = Text(text='', parent=camera.ui, position=(0, 0), origin=(0, 0),
                    scale=2, color=color.red)


class SnakeGame:
    def __init__(self):
        self.segment_entities = []
        self.food = None
        self.food_entity = None
        self.reset()

    def reset(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.pending_growth = False

        message_text.text = ''
        score_text.text = 'Score: 0'

        head = Entity(model='cube', scale=0.95, color=color.rgb(220, 60, 60))
        self.segment_entities.append(head)
        for _ in range(2):
            self.segment_entities.append(self.make_segment())
        self.update_entities()
        self.spawn_food()

    def make_segment(self):
        e = Entity(model='cube', scale=0.9, color=color.rgb(60, 220, 90))
        self.segment_entities.append(e)
        return e

    def free_cells(self):
        occupied = set(self.snake)
        return [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in occupied]

    def spawn_food(self):
        cells = self.free_cells()
        if not cells:
            self.win()
            return
        self.food = random.choice(cells)
        if self.food_entity is None:
            self.food_entity = Entity(model='cube', scale=0.7, color=color.yellow)
        self.food_entity.position = cell_pos(*self.food)

    def win(self):
        self.game_over = True
        message_text.text = 'YOU WIN! Press R to restart'

    def interval(self):
        return max(0.07, 0.22 - self.score * 0.006)

    def handle_input(self):
        if held_keys['up arrow'] or held_keys['w']:
            candidate = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            candidate = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            candidate = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            candidate = (1, 0)
        else:
            return
        # ignore direct reversal
        if candidate[0] == -self.direction[0] and candidate[1] == -self.direction[1]:
            return
        self.next_direction = candidate

    def update_entities(self):
        for ent, cell in zip(self.segment_entities, self.snake):
            ent.position = cell_pos(*cell)
        self.segment_entities[0].color = color.rgb(220, 60, 60)
        for ent in self.segment_entities[1:]:
            ent.color = color.rgb(60, 220, 90)

    def step(self):
        self.direction = self.next_direction
        dx, dz = self.direction
        hx, hz = self.snake[0]
        new = (hx + dx, hz + dz)

        # wall collision
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.die()
            return
        # self collision (tail cell will move away unless we grow)
        growing = (new == self.food)
        body_to_check = self.snake if growing else self.snake[:-1]
        if new in body_to_check:
            self.die()
            return

        self.snake = [new] + self.snake
        if growing:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            self.make_segment()  # adds an extra entity at the tail
            self.spawn_food()
        else:
            self.snake = self.snake[:-1]

        self.update_entities()

    def die(self):
        self.game_over = True
        message_text.text = 'GAME OVER\nScore: %d  -  Press R to restart' % self.score

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        self.handle_input()

        # gentle food pulse
        if self.food_entity:
            self.food_entity.scale = 0.6 + 0.15 * abs(sin(time.time() * 5))

        self.move_timer += time.dt
        if self.move_timer >= self.interval():
            self.move_timer = 0.0
            self.step()


game = SnakeGame()


def update():
    game.update()


app.run()
