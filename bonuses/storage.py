from pathlib import Path


class Database:
    def __init__(self, path: str | Path):
        self.path = path

    def initialize(self) -> None:
        raise NotImplementedError
