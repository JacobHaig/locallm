from ursina import *
import random

GRID = 20
OFF = GRID / 2


def world_pos(x, y):
    return Vec3(x - OFF + 0.5, 0.5, y - OFF + 0.5)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
window.color = color.rgb(25, 25, 35)

# Board
floor = Entity(model='cube', scale=(GRID, 1, GRID), y=-0.5, color=color.rgb(45, 95, 45))
# Grid lines
for i in range(GRID + 1):
    p = i - OFF
    Entity(model='cube', scale=(0.04, 0.02, GRID), position=(p, 0.02, 0), color=color.rgba(255, 255, 255, 60))
    Entity(model='cube', scale=(GRID, 0.02, 0.04), position=(0, 0.02, p), color=color.rgba(255, 255, 255, 60))
# Walls
wall_h = 1.2
Entity(model='cube', scale=(GRID + 2, wall_h, 1), position=(0, wall_h / 2, -OFF - 0.5), color=color.rgb(90, 90, 110))
Entity(model='cube', scale=(GRID + 2, wall_h, 1), position=(0, wall_h / 2, OFF + 0.5), color=color.rgb(90, 90, 110))
Entity(model='cube', scale=(1, wall_h, GRID + 2), position=(-OFF - 0.5, wall_h / 2, 0), color=color.rgb(90, 90, 110))
Entity(model='cube', scale=(1, wall_h, GRID + 2), position=(OFF + 0.5, wall_h / 2, 0), color=color.rgb(90, 90, 110))

# Camera looking down at an angle
camera.position = (0, 24, 24)
camera.look_at(Vec3(0, 0, 0))


class Game:
    def __init__(self):
        self.score_text = Text('Score: 0', position=(-0.85, 0.42), scale=2, color=color.white)
        self.hint_text = Text('Arrows / WASD to steer', position=(-0.85, -0.45), scale=1.4,
                              color=color.rgba(255, 255, 255, 180))
        self.msg = Text('', origin=(0, 0), y=0.05, scale=3, color=color.red)
        self.entities = []
        self.reset()

    def reset(self):
        for e in self.entities:
            destroy(e)
        self.entities = []
        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = Vec3(1, 0, 0)
        self.next_dir = Vec3(1, 0, 0)
        self.game_over = False
        self.score = 0
        self.delay = 0.25
        self.timer = 0.0
        self.food = None
        self.food_pos = None
        self.score_text.text = 'Score: 0'
        self.msg.text = ''
        for i, (x, y) in enumerate(self.snake):
            self.entities.append(Entity(model='cube', position=world_pos(x, y), scale=0.9,
                                        color=color.lime if i == 0 else color.green))
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in self.snake]
        if not free:
            self.end(win=True)
            return
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', position=world_pos(*self.food_pos), scale=0.8, color=color.red)

    def end(self, win=False):
        self.game_over = True
        self.msg.text = 'YOU WIN! Press R to restart' if win else 'GAME OVER - Press R to restart'
        if self.food:
            destroy(self.food)
            self.food = None

    def try_set_dir(self, dx, dz):
        # prevent reversing into yourself
        if (dx, dz) != (-int(self.direction.x), -int(self.direction.z)):
            self.next_dir = Vec3(dx, 0, dz)

    def handle_input(self):
        if held_keys['up arrow'] or held_keys['w']:
            self.try_set_dir(0, 1)
        if held_keys['down arrow'] or held_keys['s']:
            self.try_set_dir(0, -1)
        if held_keys['left arrow'] or held_keys['a']:
            self.try_set_dir(-1, 0)
        if held_keys['right arrow'] or held_keys['d']:
            self.try_set_dir(1, 0)

    def step(self):
        self.direction = self.next_dir
        hx, hy = self.snake[0]
        nx = hx + int(self.direction.x)
        ny = hy + int(self.direction.z)

        # wall collision
        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end()
            return
        # self collision
        if (nx, ny) in self.snake:
            self.end()
            return

        self.snake.insert(0, (nx, ny))
        if self.food_pos is not None and (nx, ny) == self.food_pos:
            self.score += 1
            self.delay = max(0.08, self.delay * 0.95)  # speed increases
            self.score_text.text = f'Score: {self.score}'
            self.spawn_food()
        else:
            self.snake.pop()

        # grow entity list if snake grew
        while len(self.entities) < len(self.snake):
            x, y = self.snake[-1]
            self.entities.append(Entity(model='cube', position=world_pos(x, y), scale=0.9, color=color.green))

        for i, (x, y) in enumerate(self.snake):
            e = self.entities[i]
            e.position = world_pos(x, y)
            e.color = color.lime if i == 0 else color.green

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        self.handle_input()

        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + abs(sin(time.time() * 4)) * 0.2

        self.timer += time.dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()


game = Game()

app.run()
