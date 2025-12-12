from sys import stdout

class Utils:
    def __init__(self, term):
        self.term = term
        self.ul, self.ur, self.dl, self.dr = '┌╭', '┐╮', '└╰', '┘╯'

        self._colors = [term.red, term.yellow, term.green, term.cyan, term.blue, term.magenta]
        # self._pip_offsets = [(2, 1), (4, 1), (2, 2), (4, 2), (2, 3), (4, 3)]
        self._pip_offsets = [(2, 1), (4, 1), (6, 1), (2, 2), (4, 2), (6, 2)]
        self._default_keys = ["qwertyuiop", "asdfghjkl:", "zxcvbnm,./"]
        self._key_pos = {self._default_keys[y][x]:(x, y) for y in range(3) for x in range(10)}
        self._7card_pos = [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1)]

    def write(self, arg, mod=''):
        stdout.write(mod + arg + self.term.normal)
        stdout.flush()
    def redraw_components(self, components):
        for comp in components:
            comp.redraw()
    def draw_box(self, x1, x2, y1, y2, round=True, mod=''):
        width = x2-x1+1
        self.write(self.term.move(y1, x1) + '╭' + '─'*(width-2) + '╮', mod=mod)
        for y in range(y1+1, y2):
            self.write(self.term.move(y, x1) + '│' + self.term.move(y, x2) + '│', mod=mod)
        self.write(self.term.move(y2, x1) + '╰' + '─'*(width-2) + '╯', mod=mod)
    def draw_full_box(self, round=True, mod=''):
        self.draw_box(0, self.term.width-1, 0, self.term.height-1, round, mod)
    def clear_box(self, x1, x2, y1, y2):
        for y in range(y1, y2+1):
            self.write(self.term.move(y, x1) + ' '*(x2-x1+1))
    def clear_full_box(self):
        self.clear_box(0, self.term.width-1, 0, self.term.height-1)
    def draw_table(self, xs, ys, round=True):
        self.draw_box(xs[0], xs[-1], ys[0], ys[-1], round)
        for x in xs[1:-1]:
            self.write(self.term.move(ys[0], x) + '┬')
            self.write(self.term.move(ys[-1], x) + '┴')
            for y in range(ys[0] + 1, ys[-1]):
                self.write(self.term.move(y, x) + '│')
        for y in ys[1:-1]:
            self.write(self.term.move(y, xs[0]) + '├' + '─'*(xs[-1]-xs[0]-1) + '┤')
            for x in xs[1:-1]:
                self.write(self.term.move(y, x) + '┼')
    def calculate_location(self, parent, location_def, size):
        match location_def['type']:
            case 'full':
                return (0, self.term.width-1, 0, self.term.height-1)
        raise Exception('Location type not found.')
    
    def draw_card(self, x1, y1, val, selected=False, key=''):
        # x2, y2 = x1 + 6, y1 + 4
        x2, y2 = x1 + 8, y1 + 3
        self.clear_box(x1, x2, y1, y2)
        self.draw_box(x1, x2, y1, y2, mod=(self.term.bold if selected else self.term.dim))
        for i in range(6):
            if not ((val >> i) & 1): 
                continue
            offset = self._pip_offsets[i]
            self.write(self.term.move(y1 + offset[1], x1 + offset[0]) + self._colors[i] + '●')
        if key:
            keyx = x2 - len(key)
            self.write(self.term.move(y2, keyx) + self.term.dim + ' ' + key)