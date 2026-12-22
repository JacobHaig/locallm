# ------------------------------------------------------------------ input
def input(key):
    k = str(key).lower() if key is not None else ''

    if k == 'escape':
        application.quit()
    elif k == 'r':
        game.reset()
    elif k in ('up arrow', 'w'):
        game.turn(UP)
    elif k in ('down arrow', 's'):
        game.turn(DOWN)
    elif k in ('left arrow', 'a'):
        game.turn(LEFT)
    elif k in ('right arrow', 'd'):
        game.turn(RIGHT)


def update():
    game.update()


app.run()
