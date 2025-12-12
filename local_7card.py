from functools import reduce
from itertools import combinations
from operator import xor
import random
from time import time_ns

"""
    interface:
    has_update      -> bool
    send_selection  -> bool
    start_game      -> bool
    abort_game      -> bool
    disconnect      -> None
"""

class Local_7Card:
    def __init__(self, user_id="me"):
        self.host = "me"
        self.players = { "me" }
        self.spectators = set()
        self.update_flag = False

        self.in_game = False
        self.start_time = 0 # ns
        self.final_time = -1 # ns
        self.scores = { "me": 0 }

        self.cards = [0]*7 # 63 different cards
        self.seed = 0
        self.deck = []

    def has_update(self):
        temp = self.update_flag
        self.update_flag = False
        return temp

    def send_selection(self, select):
        # not in game
        if not self.in_game:
            return False
        # illegal arguments
        if not (0 < len(select) <= 7 and len(select) == len(set(select)) and
                all(isinstance(i, int) and 0 <= i < 7 for i in select)):
            return False
        # illegal selection
        if reduce(xor, [self.cards[i] for i in select]) != 0:
            return False
        
        self.scores["me"] += 1
        # remove cards
        for i in select:
            self.cards[i] = 0
        # if finished
        if not self._fill_cards():
            self._end_game()
        self.update_flag = True
        return True

    def start_game(self):
        if self.in_game:
            return False
        self.in_game = True

        self.cards = [0]*7
        self._random_deck()
        self._fill_cards()

        self.final_time = -1
        self.start_time = time_ns()

        self.scores = { "me": 0 }
        
        self.update_flag = True
        return True

    def abort_game(self):
        if not self.in_game:
            return False
        self.final_time = -1
        self.in_game = False
        self.update_flag = True
        return True
    
    def disconnect(self):
        pass
    
    # helpers - should not modify update_flag

    def _fill_cards(self):
        # replace if possible else remove
        for i, n in enumerate(self.cards):
            if len(self.deck) <= 0:
                break
            if n <= 0:
                self.cards[i] = self.deck.pop()
        self.cards = [c for c in self.cards if c > 0]
        
        return self._exists_set()
    
    def _exists_set(self):
        for sz in range(2, 8):
            for comb in combinations(self.cards, sz):
                if reduce(xor, comb) == 0:
                    return True
        return False

    def _end_game(self):
        self.final_time = time_ns() - self.start_time
        self.in_game = False
    
    def _random_deck(self):
        self.seed = random.getrandbits(64)
        random.seed(self.seed)
        self.deck = list(range(1, 64))
        random.shuffle(self.deck)
