from ursina import *
import random

GRID = 20

def to_world(gx, gy):
    return Vec3(gx - GRID / 2 + 0.5, 0.5, gy - GRID / 2 + 0.5)

class Game(Entity):
    def __init__(self):
        super().__init__()
        self.food = Cube(parent=scene, scale=0.45, color=color.red,
                         texture=None, model='cube')
        self.score_text = Text(parent=camera, text='', position=(-0.85, 0.45),
                               scale=1.5, color=color.white)
        self.gameover_text = Text(parent=camera,
                                  text='GAME OVER  -  press R to restart',
                                  origin=(0, 0), scale=2, color=color.orange,
                                  enabled=False)
        self.reset()

    def clear_game(self):
        for seg in getattr(self, 'segments', []):
            destroy(seg)
        self.segments = []

    def reset(self):
        unschedule(self.step)
        self.clear_game()
        self.snake_cells = [(10, 10), (9, 10), (8, 10)]
        self.direction = Vec2(1, 0)
        self.pending = Vec2(1, 0)
        self.score = 0
        self.delay = 0.22
        self.game_over = False
        for i, cell in enumerate(self.snake_cells):
            col = color.lerp(color.green, color.green.dark, i * 0.1)
            self.segments.append(Cube(parent=scene, scale=0.5,
                                      color=col, position=to_world(*cell)))
        self.score_text.text = 'Score: 0'
        self.gameover_text.enabled = False
        self.spawn_food()
        invoke(self.step, delay=self.delay)

    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.snake_cells]
        if not free:
            self.game_over = True
            self.gameover_text.text = 'YOU WIN  -  press R to restart'
            self.gameover_text.enabled = True
            return
        self.food_cell = random.choice(free)
        self.food.position = to_world(*self.food_cell)

    def on_key_press(self, key, modifiers):
        if key == 'r':
            self.gameover_text.text = 'GAME OVER  -  press R to restart'
            self.reset()
            return
        if self.game_over:
            return
        dirs = {'up': Vec2(0, 1), 'w': Vec2(0, 1),
                'down': Vec2(0, -1), 's': Vec2(0, -1),
                'left': Vec2(-1, 0), 'a': Vec2(-1, 0),
                'right': Vec2(1, 0), 'd': Vec2(1, 0)}
        if key in dirs:
            nd = dirs[key]
            if nd != -self.pending and nd != -self.direction:
                self.pending = nd

    def step(self):
        if not self.game_over:
            self.direction = self.pending
            hx, hy = self.snake_cells[0]
            new = (hx + self.direction.x, hy + self.direction.y)
            hit_wall = not (0 <= new[0] < GRID and 0 <= new[1] < GRID)
            hit_self = new in self.snake_cells[:-1]
            if hit_wall or hit_self:
                self.game_over = True
                self.gameover_text.enabled = True
                return
            self.snake_cells.insert(0, new)
            if new == self.food_cell:
                self.score += 1
                self.score_text.text = 'Score: %d' % self.score
                self.delay = max(0.08, 0.22 - self.score * 0.004)
                self.segments.append(Cube(parent=scene, scale=0.5,
                                          color=color.green,
                                          position=to_world(*new)))
                self.spawn_food()
            else:
                self.snake_cells.pop()
                destroy(self.segments.pop())
            for seg, cell in zip(self.segments, self.snake_cells):
                seg.position = to_world(*cell)
        invoke(self.step, delay=self.delay)

def main():
    app = Ursina()
    window.title = '3D Snake'
    window.color = color.rgb(15, 15, 25)
    camera.position = (0, 24, -22)
    camera.rotation = (48, 0, 0)

    # floor
    Cube(parent=scene, position=(0, -0.25, 0), scale=(10, 0.25, 10),
         color=color.rgb(45, 95, 55), texture=None, model='cube')
    # subtle checkerboard overlay
    for x in range(GRID):
        for y in range(GRID):
            if (x + y) % 2 == 0:
                Cube(parent=scene, position=to_world(x, y), scale=(0.5, 0.01, 0.5),
                     color=color.rgb(55, 110, 65), texture=None, model='cube')

    # walls
    wall_color = color.rgb(120, 90, 60)
    Cube(parent=scene, position=(0, 0.5, GRID / 2 + 0.25),
         scale=(10, 0.5, 0.25), color=wall_color, texture=None, model='cube')
    Cube(parent=scene, position=(0, 0.5, -GRID / 2 - 0.25),
         scale=(10, 0.5, 0.25), color=wall_color, texture=None, model='cube')
    Cube(parent=scene, position=(GRID / 2 + 0.25, 0.5, 0),
         scale=(0.25, 0.5, 10), color=wall_color, texture=None, model='cube')
    Cube(parent=scene, position=(-GRID / 2 - 0.25, 0.5, 0),
         scale=(0.25, 0.5, 10), color=wall_color, texture=None, model='cube')

    Game()
    app.run()

if __name__ == '__main__':
    main()
