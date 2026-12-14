from ursina import *
import random

GRID = 20
CELL = 1.0


def cell_to_world(cell):
    x = (cell[0] - (GRID - 1) / 2) * CELL
    z = (cell[1] - (GRID - 1) / 2) * CELL
    return Vec3(x, 0.5, z)


class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.build_board()
        self.score_text = Text(parent=camera, position=(-0.85, 0.42),
                               scale=2, color=color.white)
        self.message_text = Text(parent=camera, origin=(0, 0), position=(0, 0),
                                 scale=3, color=color.white, word_wrap=True)
        self.snake_entities = []
        self.food = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           color=color.rgb(255, 60, 60))
        self.reset()

    def build_board(self):
        # floor
        Entity(model='cube', scale=(GRID + 2, 0.2, GRID + 2),
               position=(0, -0.1, 0), color=color.rgb(35, 45, 35))
        # grid lines
        for i in range(GRID + 1):
            p = (i - GRID / 2) * CELL
            Entity(model='cube', scale=(0.03, 0.01, GRID),
                   position=(p, 0.02, 0), color=color.rgb(70, 85, 70))
            Entity(model='cube', scale=(GRID, 0.01, 0.03),
                   position=(0, 0.02, p), color=color.rgb(70, 85, 70))
        # walls
        wall_h = 1.2
        wall_color = color.rgb(130, 130, 145)
        off = GRID / 2 + 0.25
        Entity(model='cube', scale=(GRID + 1, wall_h, 0.5),
               position=(0, wall_h / 2 - 0.1, off), color=wall_color)
        Entity(model='cube', scale=(GRID + 1, wall_h, 0.5),
               position=(0, wall_h / 2 - 0.1, -off), color=wall_color)
        Entity(model='cube', scale=(0.5, wall_h, GRID + 1),
               position=(off, wall_h / 2 - 0.1, 0), color=wall_color)
        Entity(model='cube', scale=(0.5, wall_h, GRID + 1),
               position=(-off, wall_h / 2 - 0.1, 0), color=wall_color)

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        self.cells = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending_direction = (1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.message_text.text = ''
        for i, cell in enumerate(self.cells):
            self.add_segment(cell, head=(i == 0))
        self.spawn_food()
        self.update_score()

    def add_segment(self, cell, head=False):
        e = Entity(model='cube', scale=(0.95, 0.95, 0.95),
                   position=cell_to_world(cell),
                   color=color.rgb(80, 230, 110) if head
                   else color.rgb(35, 165, 70))
        self.snake_entities.append(e)

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:
            self.end_game('YOU WIN!\n\nPress R to play again')
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_to_world(self.food_cell)

    def update_score(self):
        self.score_text.text = 'Score: {}'.format(self.score)

    def try_turn(self, d):
        rev_d = (-self.direction[0], -self.direction[1])
        rev_p = (-self.pending_direction[0], -self.pending_direction[1])
        if d == rev_d or d == rev_p:
            return
        self.pending_direction = d

    def handle_input(self):
        if held_keys['up arrow'] or held_keys['w']:
            self.try_turn((0, -1))
        elif held_keys['down arrow'] or held_keys['s']:
            self.try_turn((0, 1))
        elif held_keys['left arrow'] or held_keys['a']:
            self.try_turn((-1, 0))
        elif held_keys['right arrow'] or held_keys['d']:
            self.try_turn((1, 0))

    def end_game(self, msg=None):
        self.game_over = True
        self.message_text.text = msg or (
            'GAME OVER\n\nScore: {}\n\nPress R to restart'.format(self.score))

    def step(self):
        self.direction = self.pending_direction
        hx, hy = self.cells[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game()
            return

        eating = (nx, ny) == self.food_cell
        body = self.cells if eating else self.cells[:-1]

        # self collision
        if (nx, ny) in body:
            self.end_game()
            return

        self.cells.insert(0, (nx, ny))
        if eating:
            self.score += 1
            self.update_score()
            self.add_segment(self.cells[-1])  # grow: extra segment at tail
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.snake_entities.pop())

        for e, cell in zip(self.snake_entities, self.cells):
            e.position = cell_to_world(cell)

    def move_interval(self):
        # speed increases gradually with the score
        return max(0.07, 0.25 - self.score * 0.005)

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        self.handle_input()

        # food animation
        self.food.rotation_y += time.dt * 120
        self.food.y = 0.5 + sin(time.time * 5) * 0.15

        self.move_timer += time.dt
        if self.move_timer >= self.move_interval():
            self.move_timer = 0.0
            self.step()


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False

camera.position = (0, 22, -20)
camera.rotation_x = 52

Sky(color=color.rgb(15, 15, 30))
light = DirectionalLight()
light.rotation = (50, -30, 0)

game = SnakeGame()

app.run()
