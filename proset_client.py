from enum import Enum
from functools import reduce
from operator import xor
from queue import Queue
from time import time_ns

import blessed

from utils import Utils
from local_12card import Local_12Card
from local_7card import Local_7Card

class Status(Enum):
    MENU = 0
    LOCAL = 1
    TERMINATE = -1

class GameMode(Enum):
    TWELVE_CARD = 0
    SEVEN_CARD = 1

class Proset_Client:
    def __init__(self):
        self.term = blessed.Terminal()
        self.utils = Utils(self.term)
        self.status = Status.MENU
        self.data_pipe = Queue()

        self.frame_ns = 30 * 1000 # ms * 1000
        self.input_timeout = 0.02 # s

        self.main()

    def main(self):
        with self.term.fullscreen(), self.term.cbreak():
            while self.status != Status.TERMINATE:
                self.utils.write(self.term.enter_fullscreen)
                match self.status:
                    case Status.MENU:
                        self.menu()
                    case Status.LOCAL:
                        self.local()
                    case Status.TERMINATE:
                        return

    def menu(self):
        # data
        options = [
            "[1]   local 12-card",
            "[2]   local 7-card",
            "[esc] quit"
        ]
        opt_target = [
            Status.LOCAL,
            Status.LOCAL,
            Status.TERMINATE
        ]
        opt_mode = [
            GameMode.TWELVE_CARD,
            GameMode.SEVEN_CARD,
            None
        ]
        active = 0

        # screen
        self.utils.clear_full_box()
        self.utils.draw_full_box()

        # title
        title_text = "proset client owo"
        title_x, title_y = 3, 1
        self.utils.write(self.term.move(title_y, title_x) + 
                         self.term.bold + 
                         self.term.underline + 
                         title_text)

        # zoom warning
        text1 = f"your terminal: {self.term.width}x{self.term.height}"
        text2 =  "recommended:  ~96x24"
        x, y = 3, self.term.height-3
        self.utils.write(self.term.move(y, x) + self.term.dim + text1)
        self.utils.write(self.term.move(y+1, x) + self.term.dim + text2)

        # menu
        def update_active(new_active):
            nonlocal active
            text_x, text_y = 2, 2 + active
            self.utils.write(self.term.move(text_y, text_x) + self.term.dim + ' ' + options[active])
            text_x, text_y = 2, 2 + new_active
            self.utils.write(self.term.move(text_y, text_x) + self.term.dim + '>' + options[new_active])
            active = new_active
        
        for i, text in enumerate(options):
            text_x, text_y = 3, 2 + i
            self.utils.write(self.term.move(text_y, text_x) + self.term.dim + text)
        update_active(0)

        # loop
        with self.term.hidden_cursor():
            while self.status == Status.MENU:
                key = self.term.inkey()
                match key:
                    case '1':
                        self.status = Status.LOCAL
                        self.data_pipe.put(GameMode.TWELVE_CARD)
                        return
                    case '2':
                        self.status = Status.LOCAL
                        self.data_pipe.put(GameMode.SEVEN_CARD)
                        return
                match key.name:
                    case 'KEY_UP':
                        if active > 0:
                            update_active(active - 1)
                    case 'KEY_DOWN': 
                        if active < len(options) - 1:
                            update_active(active + 1)
                    case 'KEY_ENTER':
                        self.status = opt_target[active]
                        self.data_pipe.put(opt_mode[active])
                        return
                    case 'KEY_ESCAPE':
                        self.status = Status.TERMINATE
                        return

    def local(self):
        mode = self.data_pipe.get()
        match mode:
            case GameMode.TWELVE_CARD:
                self.game_12card("me", Local_12Card())
            case GameMode.SEVEN_CARD:
                self.game_7card("me", Local_7Card())
            case _:
                raise Exception("Invalid game mode.")

    def game_12card(self, user_id, server):
        # data
        last_loop_ns = time_ns()
        selected = []

        # screen
        self.utils.clear_full_box()
        self.utils.draw_full_box()

        # divider
        text_x, text_y = 2, 13
        self.utils.write(self.term.move(text_y, text_x) + "─"*(self.term.width - 4))

        # hints (start game, exit)

        # timer mm:ss OR hh:mm:ss
        def redraw_timer(ns):
            text_x, text_y = 4, 14
            s_tot = ns // (10 ** 9)
            h, r = divmod(s_tot, 3600)
            m, s = divmod(r, 60)

            text = f"{int(m):02d}:{int(s):02d}"
            if h > 0: 
                text = f"{int(h):02d}:{int(m):02d}:{int(s):02d}"
            text += ' '*(8 - len(text))
            self.utils.write(self.term.move(text_y, text_x) + text, mod=('' if server.in_game else self.term.dim))
        redraw_timer(0)

        # remaining cards
        def redraw_remct():
            text_x, text_y = 14, 14
            text = f"{len(server.deck):>2}/63 cards remaining"
            if not server.in_game:
                text = "not currently playing"
            self.utils.write(self.term.move(text_y, text_x) + text)
        redraw_remct()

        # leaderboard
        def redraw_lb():
            x1, y1, y2 = 4, 15, self.term.height - 2
            x2 = self.term.width // 2 - 1
            self.utils.clear_box(x1, x2, y1, y2)

            lb = [(~v, k) for k, v in server.scores.items()]
            lb.sort()
            for y, pair in zip(range(max(y1, y2+1-len(lb)), y2+1), lb):
                label = f"{~pair[0]:>2} {pair[1]}"
                label = label[:(x2-x1+1)]
                self.utils.write(self.term.move(y, x1) + self.term.dim + label)
        redraw_lb()

        # cards
        def handle_click(x, y): # for mouse clicks
            # self.utils.write(self.term.move(0, 0) + str(x) + ' ' + str(y))
            col = (x - 3) // 10
            row = (y - 1) // 4
            if (x - 3) % 10 != 9:
                handle_select(col, row)
        def handle_select(col, row):
            if col * 3 > len(server.cards) or col < 0 or not 0 <= row < 3:
                return
            idx = col * 3 + row
            nonlocal selected
            # select/deselect
            if idx in selected:
                selected.remove(idx)
            else:
                selected.append(idx)
            # self.utils.write(self.term.move(0, 0) + str(selected))
            # submit if 3
            if len(selected) == 3:
                server.send_selection(selected)
                selected = []
            redraw_cards()
        def redraw_cards(keys=True):
            x1, x2, y1, y2 = 3, self.term.width - 3, 1, 12
            self.utils.clear_box(x1, x2, y1, y2)
            tx, ty = 3, 1
            cx, cy = 10, 4
            cards = server.cards
            for i, val in enumerate(cards):
                row, col = i % 3, i // 3
                card_x, card_y = tx + cx * col, ty + cy * row
                self.utils.draw_card(card_x, card_y, val, selected=(i in selected), 
                                     key=(self.utils._default_keys[row][col] if keys else ''))
        redraw_cards()
        
        # loop
        def handle_ingame(key):
            redraw_timer(time_ns() - server.start_time)
            if not key:
                return
            # kb event
            if key in self.utils._key_pos:
                # self.utils.write(self.term.move(0, 0) + str(self.utils._key_pos[key]))
                handle_select(*self.utils._key_pos[key])
            # mouse event
            elif key.name == "MOUSE_LEFT":
                handle_click(*key.mouse_xy)
        def handle_outgame(key):
            if key and key.name == 'KEY_ENTER':
                server.start_game()
        with self.term.hidden_cursor(), self.term.mouse_enabled():
            while self.status == Status.LOCAL:
                key = self.term.inkey(timeout=self.input_timeout)
                if key and key.name == 'KEY_ESCAPE':
                    self.status = Status.MENU
                    server.disconnect()
                    break

                (handle_outgame, handle_ingame)[server.in_game](key)
                if server.has_update():
                    redraw_lb()
                    redraw_cards()
                    redraw_remct()

    def game_7card(self, user_id, server):
        # data
        last_loop_ns = time_ns()
        selected = []

        # screen
        self.utils.clear_full_box()
        self.utils.draw_full_box()

        # divider
        text_x, text_y = 2, 9
        self.utils.write(self.term.move(text_y, text_x) + "─"*(self.term.width - 4))

        # hints (start game, exit)

        # timer mm:ss OR hh:mm:ss
        def redraw_timer(ns):
            text_x, text_y = 4, 10
            s_tot = ns // (10 ** 9)
            h, r = divmod(s_tot, 3600)
            m, s = divmod(r, 60)

            text = f"{int(m):02d}:{int(s):02d}"
            if h > 0: 
                text = f"{int(h):02d}:{int(m):02d}:{int(s):02d}"
            text += ' '*(8 - len(text))
            self.utils.write(self.term.move(text_y, text_x) + text, mod=('' if server.in_game else self.term.dim))
        redraw_timer(0)

        # remaining cards
        def redraw_remct():
            text_x, text_y = 14, 10
            text = f"{len(server.deck):>2}/63 cards remaining"
            if not server.in_game:
                text = "not currently playing"
            self.utils.write(self.term.move(text_y, text_x) + text)
        redraw_remct()

        # leaderboard
        def redraw_lb():
            x1, y1, y2 = 4, 11, self.term.height - 2
            x2 = self.term.width // 2 - 1
            self.utils.clear_box(x1, x2, y1, y2)

            lb = [(~v, k) for k, v in server.scores.items()]
            lb.sort()
            for y, pair in zip(range(max(y1, y2+1-len(lb)), y2+1), lb):
                label = f"{~pair[0]:>2} {pair[1]}"
                label = label[:(x2-x1+1)]
                self.utils.write(self.term.move(y, x1) + self.term.dim + label)
        redraw_lb()

        # cards
        def handle_click(x, y): # for mouse clicks
            # self.utils.write(self.term.move(0, 0) + str(x) + ' ' + str(y))
            col = (x - 3) // 10
            row = (y - 1) // 4
            handle_select(col, row)
        def handle_select(col, row):
            if (col, row) not in self.utils._7card_pos:
                return
            idx = self.utils._7card_pos.index((col, row))
            nonlocal selected
            # select/deselect
            if idx in selected:
                selected.remove(idx)
            else:
                selected.append(idx)
            # self.utils.write(self.term.move(0, 0) + str(selected))
            # submit if 3
            if (selected
                and reduce(xor, [server.cards[i] for i in selected]) == 0
                and server.send_selection(selected)):
                selected = []
            redraw_cards()
        def redraw_cards(keys=True):
            x1, x2, y1, y2 = 3, self.term.width - 3, 1, 8
            self.utils.clear_box(x1, x2, y1, y2)
            tx, ty = 3, 1
            cx, cy = 10, 4
            cards = server.cards
            for i, val in enumerate(cards):
                col, row = self.utils._7card_pos[i]
                card_x, card_y = tx + cx * col, ty + cy * row
                self.utils.draw_card(card_x, card_y, val, selected=(i in selected), 
                                     key=(self.utils._default_keys[row][col] if keys else ''))
        redraw_cards()
        
        # loop
        def handle_ingame(key):
            redraw_timer(time_ns() - server.start_time)
            if not key:
                return
            # kb event
            if key in self.utils._key_pos:
                # self.utils.write(self.term.move(0, 0) + str(self.utils._key_pos[key]))
                handle_select(*self.utils._key_pos[key])
            # mouse event
            elif key.name == "MOUSE_LEFT":
                handle_click(*key.mouse_xy)
        def handle_outgame(key):
            if key and key.name == 'KEY_ENTER':
                server.start_game()
        with self.term.hidden_cursor(), self.term.mouse_enabled():
            while self.status == Status.LOCAL:
                key = self.term.inkey(timeout=self.input_timeout)
                if key and key.name == 'KEY_ESCAPE':
                    self.status = Status.MENU
                    server.disconnect()
                    break

                (handle_outgame, handle_ingame)[server.in_game](key)
                if server.has_update():
                    redraw_lb()
                    redraw_cards()
                    redraw_remct()

if __name__ == "__main__":
    Proset_Client()
