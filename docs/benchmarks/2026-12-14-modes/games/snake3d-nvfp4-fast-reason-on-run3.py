from ursina import *
import random

GRID_SIZE = 20

app = Ursina(title='3D Snake')
window.exit_button.visible = False
window.fps_counter.enabled = False

Sky(color=color.rgb(15, 15, 35))


def grid_to_world(gx, gy):
    return Vec3(gx - (GRID_SIZE - 1) / 2, 0.5, gy - (GRID_SIZE - 1) / 2)


# floor
Entity(model='cube', scale=(GRID_SIZE, 0.2, GRID_SIZE), y=-0.1, color=color.rgb(40, 100, 40))
for gx in range(GRID_SIZE):
    for gy in range(GRID_SIZE):
        if (gx + gy) % 2 == 0:
            p = grid_to_world(gx, gy)
            Entity(model='cube', scale=(0.98, 0.02, 0.98), position=(p.x, 0.01, p.z),
                   color=color.rgb(55, 125, 55))

# walls
edge = GRID_SIZE / 2 + 0.25
wall_color = color.rgb(120, 120, 130)
Entity(model='cube', scale=(GRID_SIZE + 1, 1, 0.5), position=(0, 0.5, edge), color=wall_color)
Entity(model='cube', scale=(GRID_SIZE + 1, 1, 0.5), position=(0, 0.5, -edge), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID_SIZE + 1), position=(edge, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.5, 1, GRID_SIZE + 1), position=(-edge, 0.5, 0), color=wall_color)

# camera
camera.position = (0, 20, -16)
camera.rotation = (48, 0, 0)

# UI
score_text = Text(text='Score: 0', position=(-0.85, 0.45), scale=1.8,
                  color=color.white, parent=camera)
game_over_text = Text(text='GAME OVER\nPress R to restart', origin=(0, 0),
                      position=(0, 0.1), scale=2.2, color=color.red,
                      parent=camera, enabled=False)


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.snake = []
        self.segment_entities = []
        self.food = None
        self.food_pos = None
        self.direction = Vec3(0, 0, 1)
        self.pending_dir = self.direction
        self.move_interval = 0.18
        self.min_interval = 0.06
        self.timer = 0.0
        self.game_over = False
        self.score = 0
        self.start_game()

    def start_game(self):
        for e in self.segment_entities:
            destroy(e)
        self.segment_entities = []
        self.game_over = False
        self.score = 0
        self.move_interval = 0.18
        self.timer = 0.0
        self.direction = Vec3(0, 0, 1)
        self.pending_dir = self.direction
        mid = GRID_SIZE // 2
        self.snake = [(mid + 1, mid), (mid, mid), (mid - 1, mid)]  # head first
        for i, (x, y) in enumerate(self.snake):
            col = color.lime if i == 0 else color.rgb(0, 170, 40)
            e = Entity(model='cube', scale=0.9, color=col, position=grid_to_world(x, y))
            self.segment_entities.append(e)
        score_text.text = 'Score: 0'
        game_over_text.enabled = False
        self.spawn_food()

    def spawn_food(self):
        free = [(x, y) for x in range(GRID_SIZE) for y in range(GRID_SIZE)
                if (x, y) not in self.snake]
        if not free:
            self.end_game()
            return
        self.food_pos = random.choice(free)
        if self.food is None:
            self.food = Entity(model='cube', scale=0.7, color=color.red,
                               position=grid_to_world(*self.food_pos))
        else:
            self.food.position = grid_to_world(*self.food_pos)
            self.food.enabled = True

    def end_game(self):
        self.game_over = True
        game_over_text.enabled = True

    def check_input(self):
        d = None
        if held_keys['up arrow'] or held_keys['w']:
            d = Vec3(0, 0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            d = Vec3(0, 0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            d = Vec3(-1, 0, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            d = Vec3(1, 0, 0)
        if d is not None and d != -self.direction:
            self.pending_dir = d

    def step(self):
        self.direction = self.pending_dir
        head = self.snake[0]
        new_head = (head[0] + int(self.direction.x), head[1] + int(self.direction.z))

        # wall collision
        if not (0 <= new_head[0] < GRID_SIZE and 0 <= new_head[1] < GRID_SIZE):
            self.end_game()
            return

        grow = (new_head == self.food_pos)
        body_to_check = self.snake if grow else self.snake[:-1]
        # self collision
        if new_head in body_to_check:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if grow:
            self.score += 1
            score_text.text = 'Score: ' + str(self.score)
            self.move_interval = max(self.min_interval, self.move_interval - 0.006)
            tail = self.snake[-1]
            e = Entity(model='cube', scale=0.9, color=color.rgb(0, 170, 40),
                       position=grid_to_world(*tail))
            self.segment_entities.append(e)
            self.spawn_food()
        else:
            self.snake.pop()

        for e, (x, y) in zip(self.segment_entities, self.snake):
            e.position = grid_to_world(x, y)

    def update(self):
        if self.food is not None and self.food.enabled:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.5 + abs(sin(time.time() * 4)) * 0.2

        if self.game_over:
            if held_keys['r']:
                self.start_game()
            return

        self.check_input()
        self.timer += time.dt
        while self.timer >= self.move_interval and not self.game_over:
            self.timer -= self.move_interval
            self.step()


game = Game()

app.run()
