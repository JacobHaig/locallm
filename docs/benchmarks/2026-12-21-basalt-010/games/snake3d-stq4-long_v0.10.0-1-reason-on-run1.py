from ursina import *
import random

GRID = 20


def cell_pos(gx, gz):
    """Convert grid coords (0..19) to world position."""
    return Vec3(gx - (GRID - 1) / 2, 0.5, gz - (GRID - 1) / 2)


app = Ursina()
window.title = '3D Snake'
window.fps_counter.enabled = False
window.exit_button.visible = False

# Camera looking down at the board from an angle
camera.position = (0, 22, -18)
camera.rotation_x = 50

# Board floor
Entity(model='cube', scale=(GRID, 0.5, GRID), y=-0.25,
       color=color.from_hex('#2f7a3d'))

# Walls
wall_color = color.from_hex('#7a4a2b')
hw = GRID / 2 + 0.25
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.25, z=-hw, color=wall_color)
Entity(model='cube', scale=(GRID + 1, 1, 0.5), y=0.25, z=hw, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.25, x=-hw, color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID + 1), y=0.25, x=hw, color=wall_color)


class Game:
    def __init__(self):
        self.score_text = Text(text='', parent=camera.ui, position=(-0.85, 0.45),
                               scale=1.6, color=color.white)
        self.gameover_text = Text(text='GAME OVER\n\nPress R to restart',
                                  parent=camera.ui, origin=(0, 0), scale=2,
                                  color=color.red, visible=False)
        self.food_entity = Entity(model='cube', scale=0.9, color=color.red)
        self.segment_entities = []
        self.reset()

    def reset(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.timer = 0.0
        self.game_over = False

        for gx, gz in self.snake:
            e = Entity(model='cube', scale=0.9, position=cell_pos(gx, gz),
                       color=color.green)
            self.segment_entities.append(e)
        self.segment_entities[0].color = color.lime

        self.gameover_text.visible = False
        self.spawn_food()
        self.score_text.text = 'Score: 0'

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.end_game()
            return
        self.food = random.choice(free)
        self.food_entity.position = cell_pos(*self.food) + Vec3(0, 0.1, 0)

    def end_game(self):
        self.game_over = True
        self.segment_entities[0].color = color.from_hex('#aa2222')
        self.gameover_text.visible = True

    def handle_input(self):
        if input.key_pressed('r'):
            self.reset()
            return

        # Screen-right is world -x, screen-up (far side) is world +z
        mapping = [
            (('up', 'up arrow', 'w'), (0, 1)),
            (('down', 'down arrow', 's'), (0, -1)),
            (('left', 'left arrow', 'a'), (1, 0)),
            (('right', 'right arrow', 'd'), (-1, 0)),
        ]
        for keys, d in mapping:
            if any(k in held_keys for k in keys):
                # Disallow 180-degree reversal
                if (d[0] != -self.direction[0]) or (d[1] != -self.direction[1]):
                    self.pending = d
                break

    def step(self):
        self.direction = self.pending
        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        # Wall or self collision
        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in self.snake[:-1]:
            self.end_game()
            return

        ate = (nx, nz) == self.food
        self.snake.insert(0, (nx, nz))

        if ate:
            self.score += 1
            e = Entity(model='cube', scale=0.9, position=cell_pos(nx, nz),
                       color=color.green)
            self.segment_entities.append(e)
            self.spawn_food()
            self.score_text.text = 'Score: {}'.format(self.score)
        else:
            self.snake.pop()

        for e, (gx, gz) in zip(self.segment_entities, self.snake):
            e.position = cell_pos(gx, gz)

    def update(self):
        self.handle_input()

        # Bob and spin the food
        self.food_entity.y = 0.6 + math_sin(time.time() * 4) * 0.1
        self.food_entity.rotation_y += 90 * time.dt

        if self.game_over:
            return

        # Speed gradually increases with score
        interval = max(0.07, 0.25 - 0.01 * self.score)
        self.timer += time.dt
        if self.timer >= interval:
            self.timer = 0.0
            self.step()


def math_sin(x):
    import math
    return math.sin(x)


game = Game()


def update():
    game.update()


app.run()
