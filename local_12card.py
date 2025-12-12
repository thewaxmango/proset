from functools import reduce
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

class Local_12Card:
    def __init__(self, user_id="me"):
        self.host = "me"
        self.players = { "me" }
        self.spectators = set()
        self.update_flag = False

        self.in_game = False
        self.start_time = 0 # ns
        self.final_time = -1 # ns
        self.scores = { "me": 0 }

        self.cards = [0]*12 # 63 different cards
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
        if not (len(select) == 3 and len(set(select)) == 3 and
                all(isinstance(i, int) and 0 <= i < len(self.cards) for i in select)):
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

        self.cards = []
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
        # REPLACE ZEROES if
        # deck is not empty AND (<=12 cards OR exists no solution)
        if len(self.deck) >= 3 and (len(self.cards) <= 12 or not self._exists_set()):
            for i, n in enumerate(self.cards):
                if n <= 0:
                    self.cards[i] = self.deck.pop()
        # ELSE REMOVE ZEROES
        else:
            self.cards = [c for c in self.cards if c > 0]
            
        # add cards until set exists and at least 12 cards
        while len(self.deck) >= 3 and (not self._exists_set() or len(self.cards) < 12):
            for _ in range(3):
                self.cards.append(self.deck.pop())
        return self._exists_set()
    
    def _exists_set(self):
        ncards = [c for c in self.cards if c > 0]
        pairs = [False]*64
        for i, v in enumerate(ncards):
            if pairs[v]:
                return True
            for u in ncards[:i]:
                pairs[u^v] = True
        return False

    def _end_game(self):
        self.final_time = time_ns() - self.start_time
        self.in_game = False
    
    def _random_deck(self):
        self.seed = random.getrandbits(64)
        random.seed(self.seed)
        self.deck = list(range(1, 64))
        random.shuffle(self.deck)
