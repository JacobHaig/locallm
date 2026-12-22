from ursina import *
import random

GRID = 20
START_SPEED = 0.22
MIN_SPEED = 0.07
SPEED_STEP = 0.004


def cell_to_world(pos):
    return Vec3(pos[0] - (GRID - 1) / 2, 0.5, pos[1] - (GRID - 1) / 2)


def app():
    ursina = Ursina()
    window.title = '3D Snake'
    window.color = Color(0.15, 0.15, 0.2)

    camera.position = (0, 22, -18)
    camera.look_at(Vec3(0, 0, 0))

    # Board
    board = Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
                   color=Color(0.2, 0.35, 0.2), texture='white_cube',
                   texture_scale=(GRID, GRID))
    # Checker tiles
    for x in range(GRID):
        for z in range(GRID):
            if (x + z) % 2 == 0:
                Entity(model='plane', scale=(1, 1, 1),
                       position=(x - (GRID - 1) / 2, 0.01, z - (GRID - 1) / 2),
                       color=Color(0.25, 0.42, 0.25))

    # Walls
    wall_color = Color(0.45, 0.3, 0.2)
    half = GRID / 2
    Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, -half - 0.25), color=wall_color)
    Entity(model='cube', scale=(GRID + 1, 1.2, 0.5), position=(0, 0.6, half + 0.25), color=wall_color)
    Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(-half - 0.25, 0.6, 0), color=wall_color)
    Entity(model='cube', scale=(0.5, 1.2, GRID + 1), position=(half + 0.25, 0.6, 0), color=wall_color)

    # UI
    score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=2, color=color.white)
    speed_text = Text(text='', position=(-0.85, 0.38), scale=1.4, color=color.orange)
    msg_text = Text(text='', position=(0, 0), origin=(0, 0), scale=3, color=color.red)

    class SnakeGame:
        def __init__(self):
            self.snake = []
            self.segments = []
            self.direction = Vec3(1, 0, 0)
            self.next_direction = Vec3(1, 0, 0)
            self.score = 0
            self.game_over = False
            self.timer = 0
            self.interval = START_SPEED
            self.head_entity = None
            self.food = None
            self.reset()

        def reset(self):
            for s in self.segments:
                destroy(s)
            if self.food:
                destroy(self.food)
            self.snake = [(5, 10), (4, 10), (3, 10)]
            self.direction = Vec3(1, 0, 0)
            self.next_direction = Vec3(1, 0, 0)
            self.score = 0
            self.game_over = False
            self.interval = START_SPEED
            self.timer = 0
            self.segments = []
            for i, cell in enumerate(self.snake):
                is_head = (i == 0)
                e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                          position=cell_to_world(cell),
                          color=Color(0.1, 0.9, 0.3) if is_head else Color(0.1, 0.7, 0.25))
                if is_head:
                    self.head_entity = e
                self.segments.append(e)
            score_text.text = 'Score: 0'
            speed_text.text = ''
            msg_text.text = ''
            self.spawn_food()

        def occupied(self, cell):
            return cell in self.snake

        def spawn_food(self):
            free = [(x, z) for x in range(GRID) for z in range(GRID)
                    if not self.occupied((x, z))]
            if not free:
                self.win()
                return
            cell = random.choice(free)
            self.food_pos = cell
            self.food = Entity(model='cube', scale=(0.7, 0.7, 0.7),
                               position=cell_to_world(cell) + Vec3(0, 0.15, 0),
                               color=color.red)

        def win(self):
            self.game_over = True
            msg_text.text = 'YOU WIN!'
            msg_text.color = color.gold

        def set_direction(self, d):
            # prevent reversing
            if d.x == -self.direction.x and d.z == -self.direction.z:
                return
            self.next_direction = d

        def step(self):
            self.direction = self.next_direction
            head = self.snake[0]
            new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

            # wall collision
            if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
                self.die()
                return

            grow = (new_head == self.food_pos)
            # self collision (tail moves away unless growing)
            body = self.snake if grow else self.snake[:-1]
            if new_head in body:
                self.die()
                return

            self.snake.insert(0, new_head)

            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                      position=cell_to_world(new_head),
                      color=Color(0.1, 0.9, 0.3))
            self.segments.insert(0, e)

            if grow:
                self.score += 1
                score_text.text = f'Score: {self.score}'
                speed_text.text = f'Speed: {1.0 / self.interval:.1f} steps/s'
                self.interval = max(MIN_SPEED, self.interval - SPEED_STEP)
                self.spawn_food()
            else:
                removed = self.snake.pop()
                seg = self.segments.pop()
                destroy(seg)

            # update positions/colors
            self.head_entity.color = Color(0.1, 0.9, 0.3)
            for i, s in enumerate(self.segments):
                s.position = cell_to_world(self.snake[i])
                s.color = Color(0.1, 0.9, 0.3) if i == 0 else Color(0.1, 0.7, 0.25)

        def die(self):
            self.game_over = True
            self.head_entity.color = color.red
            msg_text.text = 'GAME OVER\nPress R to restart'
            msg_text.color = color.red

        def update(self, dt):
            if self.game_over:
                return
            self.timer += dt
            if self.timer >= self.interval:
                self.timer = 0
                self.step()

    def input(key):
        if key in ('up arrow', 'w'):
            game.set_direction(Vec3(0, 0, 1))
        elif key in ('down arrow', 's'):
            game.set_direction(Vec3(0, 0, -1))
        elif key in ('left arrow', 'a'):
            game.set_direction(Vec3(-1, 0, 0))
        elif key in ('right arrow', 'd'):
            game.set_direction(Vec3(1, 0, 0))
        elif key == 'r':
            game.reset()

    game = SnakeGame()

    def update():
        game.update(time.dt)

    Application.update = update
    Ursina().run()


app()
