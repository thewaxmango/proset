import socketio

"""
    interface:
    has_update      -> bool
    send_selection  -> bool
    start_game      -> bool
    abort_game      -> bool
"""

class Proset_Lobby:
    def __init__(self, user_id, lobby_id):
        self.sio = socketio.Client()
        self.update_flag = False

        # sio.connect('')
        self._register_handlers()

        self.host = "me"
        self.players = { "me" }
        self.spectators = set()
        self.in_game = False

        self.start_time = 0 # ns
        self.final_time = -1 # ns
        self.scores = { "me": 0 }

        self.cards = [0]*12 # 63 different cards
        self.seed = 0
        self.deck = []

    def has_update(self):
        ...

    def send_selection(self, select, user_id=''):
        ...

    def start_game(self, user_id=''):
        ...

    def abort_game(self, user_id=''):
        ...
        self.sio.emit('message', {'text': text})
    
    def disconnect(self):
        ...
        self.sio.disconnect()
        

    def _register_handlers(self):
        @self.sio.event
        def message(data):
            ...
    
    
    def _lobby_data(self, lobby_id):
        ...
