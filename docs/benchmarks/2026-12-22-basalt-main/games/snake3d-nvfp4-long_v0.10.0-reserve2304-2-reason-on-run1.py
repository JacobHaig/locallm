from ursina import *
from ursina.shaders import lit_with_shadows_shader
import random

GRID = 20          # board size (cells per side)
OFF = GRID / 2.0 - 0.5  # world offset so grid is centered on origin


class Snake3D:
    def __init__(self):
        app = Ursina()
        window.title = '3D Snake'
        window.color = color.rgb(20, 20, 35)

        # camera looking down at an angle
        camera.position = (0, 24, -20)
        camera.rotation = (52, 0, 0)

        DirectionalLight(position=(10, 20, -10), shadows=True)
        AmbientLight(color=color.rgb(80, 80, 100))

        # board (floor)
        self.floor = Entity(
            model='plane', scale=(GRID, GRID, GRID),
            position=(0, -0.5, 0), color=color.rgb(45, 90, 55),
            shader=lit_with_shadows_shader, receiver=True
        )
        self.grid_decor()

        # walls around the board
        self.walls = []
        wc = color.rgb(120, 120, 130)
        wall_specs = [
            ((0, 0, -OFF - 1), (GRID + 2, 1, 1)),
            ((0, 0, OFF + 1),  (GRID + 2, 1, 1)),
            ((-OFF - 1, 0, 0), (1, 1, GRID)),
            ((OFF + 1, 0, 0),  (1, 1, GRID)),
        ]
        for pos, scl in wall_specs:
            w = Entity(model='cube', position=pos, scale=scl,
                       color=wc, shader=lit_with_shadows_shader, collider=None)
            self.walls.append(w)

        # snake head material
        self.head_mat = Entity(model='cube', scale=(0.9, 0.9, 0.9),
                               color=color.rgb(60, 220, 90), enabled=False,
                               shader=lit_with_shadows_shader)
        self.body_mat = Entity(model='cube', scale=(0.85, 0.85, 0.85),
                               color=color.rgb(30, 170, 70), enabled=False,
                               shader=lit_with_shadows_shader)
        self.food_mat = Entity(model='cube', scale=(0.8, 0.8, 0.8),
                               color=color.rgb(240, 70, 70), enabled=False,
                               shader=lit_with_shadows_shader)

        # score display
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               origin=(-0.5, 0.5), scale=1.6, color=color.white)
        self.gameover_text = Text(text='GAME OVER - press R to restart',
                                  position=(0, 0), scale=2,
                                  color=color.rgb(255, 80, 80), enabled=False)
        self.hint_text = Text(text='Steer with Arrow Keys / WASD',
                              position=(-0.85, -0.45), origin=(-0.5, -0.5),
                              scale=1.2, color=color.rgba(255, 255, 255, 160))

        self.build_scene()

    def grid_decor(self):
        # subtle checkerboard tiles
        for x in range(GRID):
            for z in range(GRID):
                if (x + z) % 2 == 0:
                    Entity(model='plane', scale=(1, 1, 1),
                           position=(x - OFF, -0.49, z - OFF),
                           rotation_x=90, color=color.rgb(55, 105, 65))

    def world(self, cell):
        gx, gz = cell
        return Vec3(gx - OFF, 0, gz - OFF)

    def clear_snake(self):
        for e in self.snake_entities:
            destroy(e)
        self.snake_entities = []

    def build_scene(self):
        # clear old food if present
        if hasattr(self, 'food') and self.food:
            destroy(self.food)

        self.game_over = False
        self.score = 0
        self.grow = 0
        self.tick = 0.18
        self.elapsed = 0.0
        self.direction = (1, 0)          # start moving +x
        self.pending = (1, 0)

        self.clear_snake()
        mid = GRID // 2
        self.pos = [(mid - i, mid) for i in range(3)]  # head first

        for i, cell in enumerate(self.pos):
            proto = self.head_mat if i == 0 else self.body_mat
            e = duplicate(proto, parent=scene)
            e.position = self.world(cell)
            self.snake_entities.append(e)

        self.spawn_food()
        self.update_score_text()
        self.gameover_text.enabled = False

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.pos]
        if not free:
            self.end_game()
            return
        cell = random.choice(free)
        self.food = duplicate(self.food_mat, parent=scene)
        self.food.position = self.world(cell)
        self.food_cell = cell

    def update_score_text(self):
        self.score_text.text = f'Score: {self.score}'

    def end_game(self):
        self.game_over = True
        self.gameover_text.enabled = True

    def input(self, key):
        if key == 'r' and self.game_over:
            self.build_scene()

    def poll_input(self):
        d = self.direction
        if held_keys['up arrow'] or held_keys['w']:
            self.pending = (0, 1)
        elif held_keys['down arrow'] or held_keys['s']:
            self.pending = (0, -1)
        elif held_keys['left arrow'] or held_keys['a']:
            self.pending = (-1, 0)
        elif held_keys['right arrow'] or held_keys['d']:
            self.pending = (1, 0)
        # forbid reversing straight into yourself
        if (self.pending[0] == -d[0] and self.pending[1] == -d[1]):
            self.pending = d
        self.direction = self.pending

    def step(self):
        self.poll_input()
        dx, dz = self.direction
        hx, hz = self.pos[0]
        nx, nz = hx + dx, hz + dz

        # wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        new_head = (nx, nz)
        # self collision (tail cell is free if we don't grow this step)
        check = self.pos[:-1] if self.grow == 0 else self.pos
        if new_head in check:
            self.end_game()
            return

        # move: insert new head
        self.pos.insert(0, new_head)
        e = duplicate(self.head_mat, parent=scene)
        e.position = self.world(new_head)
        self.snake_entities.insert(0, e)

        # demote old head to body color
        if len(self.snake_entities) > 1:
            self.snake_entities[1].color = color.rgb(30, 170, 70)

        ate = (new_head == self.food_cell)
        if ate:
            self.score += 1
            self.grow += 1
            self.update_score_text()
            # speed increases gradually
            self.tick = max(0.06, 0.18 - self.score * 0.006)
            destroy(self.food)
            self.spawn_food()

        if self.grow > 0:
            self.grow -= 1
        else:
            tail = self.snake_entities.pop()
            destroy(tail)
            self.pos.pop()

        # reposition all segments (safe after insert/pop)
        for i, cell in enumerate(self.pos):
            if i < len(self.snake_entities):
                self.snake_entities[i].position = self.world(cell)

    def update(self):
        if self.game_over:
            return
        self.elapsed += time.dt
        while self.elapsed >= self.tick:
            self.elapsed -= self.tick
            self.step()
            if self.game_over:
                break
        # gentle food spin
        if not self.game_over and self.food:
            self.food.rotation_y += 90 * time.dt
            self.food.y = 0.15 + 0.15 * abs(sin(time.time() * 4))


if __name__ == '__main__':
    Snake3D().run()
