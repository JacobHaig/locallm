from ursina import *
import random

GRID = 20


def cell_to_world(x, z):
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        # board
        Entity(model='plane', scale=(GRID, 1, GRID), texture='white_cube',
               texture_scale=(GRID, GRID), color=color.dark_gray,
               position=(0, 0, 0), double_sided=True)

        # border walls so the edges are visible
        wc = color.gray
        Entity(model='cube', scale=(GRID + 0.4, 0.5, 0.2), position=(0, 0.25, -GRID / 2 - 0.1), color=wc)
        Entity(model='cube', scale=(GRID + 0.4, 0.5, 0.2), position=(0, 0.25, GRID / 2 + 0.1), color=wc)
        Entity(model='cube', scale=(0.2, 0.5, GRID + 0.4), position=(-GRID / 2 - 0.1, 0.25, 0), color=wc)
        Entity(model='cube', scale=(0.2, 0.5, GRID + 0.4), position=(GRID / 2 + 0.1, 0.25, 0), color=wc)

        # camera looking down at an angle
        self.cam_target = Entity(position=(0, 0, 0), visible=False)
        camera.position = (0, 20, -16)
        camera.look_at(self.cam_target)

        self.score_text = Text(text='', position=(-0.85, 0.45), scale=2, color=color.white)
        self.game_over_text = Text(text='', position=(0, 0), scale=3, color=color.red)
        self.game_over_text.enabled = False

        self.snake_entities = []
        self.food = None
        self.food_pos = None
        self.reset()

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []
        if self.food:
            destroy(self.food)
            self.food = None

        mid = GRID // 2
        self.snake = [Vec2(mid, mid), Vec2(mid - 1, mid), Vec2(mid - 2, mid)]
        for seg in self.snake:
            e = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=cell_to_world(seg.x, seg.y), color=color.green)
            self.snake_entities.append(e)
        self.snake_entities[0].color = color.lime

        self.direction = Vec2(1, 0)
        self.score = 0
        self.game_over = False
        self.move_timer = 0.0
        self.game_over_text.enabled = False
        self.spawn_food()
        self.update_score()

    @property
    def move_interval(self):
        # speed gradually increases with the score
        return max(0.07, 0.25 - self.score * 0.006)

    def spawn_food(self):
        occupied = {(s.x, s.y) for s in self.snake}
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in occupied]
        if not free:
            self.game_over_text.text = 'YOU WIN!\nPress R to restart'
            self.game_over_text.enabled = True
            self.game_over = True
            return
        x, z = random.choice(free)
        self.food_pos = Vec2(x, z)
        self.food = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                           position=cell_to_world(x, z), color=color.red)

    def update_score(self):
        self.score_text.text = f'Score: {self.score}   Length: {len(self.snake)}'

    def handle_input(self):
        want = None
        if held_keys['up arrow'] or held_keys['w']:
            want = Vec2(0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            want = Vec2(0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            want = Vec2(-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            want = Vec2(1, 0)
        if want and want != -self.direction:
            self.direction = want

    def update(self):
        if self.food:
            self.food.y = 0.5 + sin(time.time() * 5) * 0.15

        if self.game_over:
            if held_keys['r']:
                self.reset()
            return

        self.handle_input()
        self.move_timer += time.dt
        while self.move_timer >= self.move_interval:
            self.move_timer -= self.move_interval
            self.step()
            if self.game_over:
                break

    def step(self):
        new_head = self.snake[0] + self.direction
        body = {(s.x, s.y) for s in self.snake[:-1]}
        hit_wall = not (0 <= new_head.x < GRID and 0 <= new_head.y < GRID)
        if hit_wall or (new_head.x, new_head.y) in body:
            self.game_over = True
            self.game_over_text.text = 'GAME OVER\nPress R to restart'
            self.game_over_text.enabled = True
            return

        self.snake.insert(0, new_head)
        if new_head == self.food_pos:
            self.score += 1
            self.update_score()
            self.snake_entities.append(
                Entity(model='cube', scale=(0.9, 0.9, 0.9),
                       position=cell_to_world(new_head.x, new_head.y), color=color.green))
            self.spawn_food()
        else:
            destroy(self.snake_entities.pop())

        for i, seg in enumerate(self.snake):
            self.snake_entities[i].position = cell_to_world(seg.x, seg.y)
        self.snake_entities[0].color = color.lime


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.color = color.rgb(30, 30, 40)

game = SnakeGame()


def update():
    game.update()


app.run()
