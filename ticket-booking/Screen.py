class Screen:
    def __init__(self, id: int, name: str, seats: list):
        self.id = id
        self.name = name
        self.seats = seats  # List[Seat]