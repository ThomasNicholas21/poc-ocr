from abc import ABC, abstractmethod
from typing import Dict, Iterator


class BaseParser(ABC):
    @abstractmethod
    def parse(self, file_path: str) -> Iterator[Dict[str, str]]:
        pass
