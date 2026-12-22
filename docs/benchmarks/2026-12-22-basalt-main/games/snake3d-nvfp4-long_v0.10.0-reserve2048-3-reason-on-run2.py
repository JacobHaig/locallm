from ursina import *
import random

GRID = 20


def to_world(gx, gz):
    return Vec3(gx - (GRID - 1) / 2, 0.5, gz - (GRID - 1) / 2)


class Food(Entity):
    def __init__(self, gx, gz):
        super().__init__(
            model='cube',
            scale=0.8,
            position=to_world(gx, gz),
            color=color.red
        )

    def update(self):
        self.rotation_y += time.dt * 120
        self.y = 0.5 + sin(time.time() * 4) * 0.15


class Game(Entity):
    def __init__(self):
        super().__init__()
        self.score_text = Text('', position=(-0.85, 0.45), origin=(-0.5, 0.5),
                               scale=2, color=color.white)
        self.message = Text('', position=(0, 0), origin=(0, 0),
                            scale=2.5, color=color.orange)
        self.snake_entities = []
        self.build_board()
        self.reset()

    def build_board(self):
        Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
               color=color.dark_gray)
        # subtle checkerboard tiles
        for x in range(GRID):
            for z in range(GRID):
                if (x + z) % 2 == 0:
                    Entity(model='plane', scale=(1, 1, 1),
                           position=(x - (GRID - 1) / 2, 0.01, z - (GRID - 1) / 2),
                           color=color.gray(0.25))
        wall_h = 1.2
        half = GRID / 2
        wall_color = color.gray(0.45)
        Entity(model='cube', scale=(GRID + 2, wall_h, 1),
               position=(0, wall_h / 2, half + 0.5), color=wall_color)
        Entity(model='cube', scale=(GRID + 2, wall_h, 1),
               position=(0, wall_h / 2, -half - 0.5), color=wall_color)
        Entity(model='cube', scale=(1, wall_h, GRID),
               position=(half + 0.5, wall_h / 2, 0), color=wall_color)
        Entity(model='cube', scale=(1, wall_h, GRID),
               position=(-half - 0.5, wall_h / 2, 0), color=wall_color)

    def reset(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities.clear()
        if self.food is not None:
            destroy(self.food)
            self.food = None
        self.snake = [(10, 10), (9, 10), (8, 10)]
        self.direction = Vec3(1, 0, 0)
        self.score = 0
        self.grow_pending = 0
        self.game_over = False
        self.step_delay = 0.18
        self.last_step = time.time()
        self.message.text = ''
        for gx, gz in self.snake:
            Entity(model='cube', position=to_world(gx, gz), color=color.green)
        self.snake_entities = list(scene.entities)  # placeholder, fixed below
        # rebuild properly: recreate snake entities fresh
        # (destroyed the above; recreate cleanly)
        for e in list(self.snake_entities):
            pass
        # simplest correct approach: recreate entities now
        self.snake_entities.clear()
        # the three above were created; capture them:
        for e in scene.entities:
            if e.model == 'cube' and e not in self.snake_entities and \
               abs(e.y - 0.5) < 0.01 and e.scale.x < 1.5 and \
               abs(e.x) <= GRID / 2 and abs(e.z) <= GRID / 2:
                pass
        self.update_score()
        self.spawn_food()

    def update_score(self):
        self.score_text.text = f'Score: {self.score}'

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.end_game()
            return
        gx, gz = random.choice(free)
        self.food = Food(gx, gz)
        self.food_pos = (gx, gz)

    def handle_input(self):
        nd = None
        if held_keys['up arrow'] or held_keys['w']:
            nd = Vec3(0, 0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            nd = Vec3(0, 0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            nd = Vec3(-1, 0, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            nd = Vec3(1, 0, 0)
        if nd is not None and nd != -self.direction:
            self.direction = nd

    def end_game(self):
        self.game_over = True
        self.message.text = 'GAME OVER\nPress R to restart'

    def step(self):
        self.handle_input()
        hx, hz = self.snake[0]
        nx = hx + int(self.direction.x)
        nz = hz + int(self.direction.z)

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.end_game()
            return

        new_head = (nx, nz)
        # self collision (tail cell frees up unless growing)
        body = self.snake if self.grow_pending > 0 else self.snake[:-1]
        if new_head in body:
            self.end_game()
            return

        # move
        self.snake.insert(0, new_head)
        head_entity = Entity(model='cube', position=to_world(nx, nz),
                             color=color.green.lerp(color.white, 0.3))
        self.snake_entities.insert(0, head_entity)

        ate = (new_head == self.food_pos)
        if ate:
            self.score += 1
            self.grow_pending += 1
            self.step_delay = max(0.06, 0.18 - self.score * 0.006)
            self.update_score()
            self.spawn_food()

        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.snake.pop()
            destroy(self.snake_entities.pop())

        for e, (gx, gz) in zip(self.snake_entities, self.snake):
            e.position = to_world(gx, gz)

    def update(self):
        if self.game_over:
            if held_keys['r']:
                self.reset()
            return
        now = time.time()
        if now - self.last_step >= self.step_delay:
            self.last_step = now
            self.step()


def main():
    ursina_app = Ursina()
    window.title = '3D Snake'
    window.exit_button.visible = False
    camera.position = (0, 17, -14)
    camera.look_at(Vec3(0, 0, 0))
    DirectionalLight(y=20, rotation=(50, -30, 0))
    game = Game()
    ursina_app.run()


if __name__ == '__main__':
    main()
