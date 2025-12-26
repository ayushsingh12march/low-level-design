from Location import Location


class Theatre:
    def __init__(self, id: int, name: str, location: Location, screens: list):
        self.id = id
        self.name = name
        self.location = location
        self.screens = screens