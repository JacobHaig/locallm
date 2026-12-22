import random
from ursina import *

GRID = 20  # 20x20 board

app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(15, 15, 25)
window.exit_button.visible = False

camera.position = (0, 20, -18)
camera.rotation_x = 52
DirectionalLight(position=(5, 10, -5))
AmbientLight(color=color.rgba(120, 120, 150, 1))

# Board
board = Entity(model='plane', scale=(GRID, GRID, 1), origin_y=0.5,
               texture='white_cube', texture_scale=(GRID, GRID),
               color=color.rgb(35, 75, 40))

# Walls
wall_color = color.rgb(90, 90, 110)
walls = []
w1 = Entity(model='cube', color=wall_color, position=(0, 0.5, GRID / 2),
            scale=(GRID + 1, 1, 1), origin_y=0.5)
w2 = Entity(model='cube', color=wall_color, position=(0, 0.5, -GRID / 2),
            scale=(GRID + 1, 1, 1), origin_y=0.5)
w3 = Entity(model='cube', color=wall_color, position=(GRID / 2, 0.5, 0),
            scale=(1, 1, GRID + 1), origin_y=0.5)
w4 = Entity(model='cube', color=wall_color, position=(-GRID / 2, 0.5, 0),
            scale=(1, 1, GRID + 1), origin_y=0.5)
walls.extend([w1, w2, w3, w4])

score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.5,
                  color=color.white, origin=(0, 0))
msg_text = Text(text='', position=(0, 0.1), scale=2, color=color.orange,
                origin=(0, 0))

DIRS = {
    'up': Vec2(0, 1), 'down': Vec2(0, -1),
    'left': Vec2(-1, 0), 'right': Vec2(1, 0)
}

def world_pos(cell):
    return Vec3(cell.x - (GRID - 1) / 2, 0.5, cell.y - (GRID - 1) / 2)

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        for e in self.snake:
            destroy(e)
        destroy(self.food)
        self.snake = []
        self.cells = []
        mid = GRID // 2
        for i in range(3):
            cell = Vec2(mid - i, mid)
            self.cells.append(cell)
            self.snake.append(Entity(model='cube', color=color.rgb(80, 200, 80),
                                     position=world_pos(cell), scale=0.9))
        self.direction = DIRS['up']
        self.pending = self.direction
        self.score = 0
        self.game_over = False
        self.timer = 0.0
        self.move_interval = 0.28
        score_text.text = 'Score: 0'
        msg_text.text = ''
        self.spawn_food()

    def occupied(self):
        return set(self.cells)

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if Vec2(x, y) not in self.occupied()]
        if not free:
            self.end('You Win!')
            return
        cell = Vec2(*random.choice(free))
        self.food_pos = cell
        self.food = Entity(model='cube', color=color.rgb(220, 60, 60),
                           position=world_pos(cell), scale=0.8)
        self.food.rotation_y = 45

    def end(self, message):
        self.game_over = True
        msg_text.text = message + '\nPress R to restart'
        destroy(self.food)
        self.food = Entity(parent=scene, enabled=False)

    def set_direction(self, name):
        new = DIRS[name]
        # prevent reversing into yourself
        if new + self.direction != Vec2(0, 0):
            self.pending = new

    def step(self):
        self.direction = self.pending
        head = self.cells[0] + self.direction

        # wall collision
        if head.x < 0 or head.x >= GRID or head.y < 0 or head.y >= GRID:
            self.end('Game Over! You hit a wall.')
            return

        grow = (head == self.food_pos)
        body_to_check = self.cells if grow else self.cells[:-1]
        if head in body_to_check:
            self.end('Game Over! You hit yourself.')
            return

        # move snake
        self.cells.insert(0, head)
        seg = Entity(model='cube', color=color.rgb(80, 200, 80),
                     position=world_pos(head), scale=0.9)
        self.snake.insert(0, seg)

        if grow:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            self.move_interval = max(0.08, 0.28 - self.score * 0.008)
            destroy(self.food)
            self.spawn_food()
            if self.game_over:
                return
        else:
            self.cells.pop()
            tail = self.snake.pop()
            destroy(tail)

        # animate snake positions smoothly-ish
        for e, c in zip(self.snake, self.cells):
            animate_value('position', e, target=world_pos(c),
                          duration=self.move_interval * 0.8)
            animate_value('scale', e, target=0.9, duration=0.05)
        animate_value('scale', seg, target=1.0, duration=self.move_interval * 0.8)
        animate_value('rotation_y', self.food, target=self.food.rotation_y + 360,
                      duration=self.move_interval, curves=['linear'])

game = Game()

def input(key):
    if key in ('up arrow', 'w'):
        game.set_direction('up')
    elif key in ('down arrow', 's'):
        game.set_direction('down')
    elif key in ('left arrow', 'a'):
        game.set_direction('left')
    elif key in ('right arrow', 'd'):
        game.set_direction('right')
    elif key == 'r':
        game.reset()

def update():
    if not game.game_over:
        game.timer += time.dt
        if game.timer >= game.move_interval:
            game.timer = 0.0
            game.step()

app.run()
