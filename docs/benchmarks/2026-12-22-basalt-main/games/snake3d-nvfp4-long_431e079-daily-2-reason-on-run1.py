from ursina import *
import random, math

GRID = 20

def cell_to_world(pos):
    x, y = pos
    return Vec3(x - GRID / 2 + 0.5, 0.5, y - GRID / 2 + 0.5)

class SnakeGame:
    def __init__(self):
        self.board = []
        for x in range(GRID + 1):
            Entity(parent=self.board_parent, model='cube', scale=(1, 0.5, 0.2),
                   position=(x - GRID / 2, 0.25, -GRID / 2 - 0.1), color=color.gray)
            Entity(parent=self.board_parent, model='cube', scale=(1, 0.5, 0.2),
                   position=(x - GRID / 2, 0.25, GRID / 2 + 0.1), color=color.gray)
            Entity(parent=self.board_parent, model='cube', scale=(0.2, 0.5, 1),
                   position=(-GRID / 2 - 0.1, 0.25, x - GRID / 2), color=color.gray)
            Entity(parent=self.board_parent, model='cube', scale=(0.2, 0.5, 1),
                   position=(GRID / 2 + 0.1, 0.25, x - GRID / 2), color=color.gray)
        for x in range(GRID):
            for y in range(GRID):
                c = color.dark_green if (x + y) % 2 == 0 else color.green
                Entity(parent=self.board_parent, model='cube', scale=(0.96, 0.1, 0.96),
                       position=cell_to_world((x, y)) - Vec3(0, 0.45, 0), color=c)
        self.restart()

    def restart(self):
        for e in self.snake_entities:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.snake_entities = []
        for i, pos in enumerate(self.snake):
            e = Entity(parent=self.board_parent, model='cube', scale=0.9,
                       position=cell_to_world(pos),
                       color=color.lime if i == 0 else color.dark_green)
            self.snake_entities.append(e)
        self.direction = Vec3(1, 0, 0)
        self.next_direction = self.direction
        self.score = 0
        self.alive = True
        self.step_time = 0.22
        self.timer = 0.0
        self.game_over_text.enabled = False
        self.update_score()
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in self.snake]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        self.food = Entity(parent=self.board_parent, model='cube', scale=0.8,
                           position=cell_to_world(self.food_pos), color=color.red)

    def win(self):
        self.alive = False
        self.game_over_text.text = 'YOU WIN!\nScore: %d\n\nPress R to restart' % self.score
        self.game_over_text.enabled = True

    def update_score(self):
        self.score_text.text = 'Score: %d   Speed: %.2f' % (self.score, 1 / self.step_time)

    def game_over(self):
        self.alive = False
        self.snake_entities[0].color = color.red
        self.game_over_text.text = 'GAME OVER\nScore: %d\n\nPress R to restart' % self.score
        self.game_over_text.enabled = True

    def step(self):
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        if not (0 <= new_head[0] < GRID and 0 <= new_head[1] < GRID):
            self.game_over()
            return
        eating = new_head == self.food_pos
        body = self.snake if eating else self.snake[:-1]
        if new_head in body:
            self.game_over()
            return

        self.snake.insert(0, new_head)
        e = Entity(parent=self.board_parent, model='cube', scale=0.9,
                   position=cell_to_world(new_head),
                   color=color.lime if len(self.snake) == 1 else color.dark_green)
        self.snake_entities.insert(0, e)

        if eating:
            self.score += 1
            self.step_time = max(0.07, self.step_time * 0.97)
            destroy(self.food)
            self.food = None
            self.spawn_food()
            self.update_score()
        else:
            destroy(self.snake_entities.pop())

        self.snake_entities[0].color = color.lime
        self.snake_entities[0].position = cell_to_world(self.snake[0])

    def input(self, key):
        if not self.alive:
            if key == 'r':
                self.restart()
            return
        if key in ('up arrow', 'w'):
            self.next_direction = Vec3(0, 0, 1)
        elif key in ('down arrow', 's'):
            self.next_direction = Vec3(0, 0, -1)
        elif key in ('left arrow', 'a'):
            self.next_direction = Vec3(-1, 0, 0)
        elif key in ('right arrow', 'd'):
            self.next_direction = Vec3(1, 0, 0)

    def update(self):
        if not self.alive:
            return
        if self.next_direction != self.direction * -1:
            self.direction = self.next_direction
        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.step()

app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

sky = Sky(color=Color(0.1, 0.1, 0.2))
DirectionalLight(y=50, shadows=True)

cam_height, cam_dist = 24, 16
camera.position = (0, cam_height, cam_dist)
camera.rotation_x = -math.degrees(math.atan2(cam_height, cam_dist))

board_parent = Entity(name='board')

Text(text='Score: 0', position=(-0.85, 0.45), scale=2, origin=(-0.5, 0.5), color=color.white)
score_text = Text(text='Score: 0', position=(-0.85, 0.42), scale=1.6, origin=(-0.5, 0.5), color=color.white)
Text(text='Arrow keys / WASD to steer', position=(-0.85, -0.45), scale=1.2, color=color.light_gray)
game_over_text = Text(text='', position=(0, 0.05), scale=2.5, origin=(0.5, 0.5),
                      color=color.orange, word_wrap=True)
game_over_text.enabled = False

game = SnakeGame()
app.run()
