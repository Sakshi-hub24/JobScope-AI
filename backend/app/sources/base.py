from abc import ABC, abstractmethod
from typing import Any


class BaseAdapter(ABC):
    """Common interface for job-source adapters."""

    @abstractmethod
    def fetch(self) -> list[dict[str, Any]]:
        """Fetch raw job records from a source."""
        raise NotImplementedError

    @abstractmethod
    def normalize(self, raw: dict[str, Any]) -> dict[str, Any]:
        """Convert one raw source record to the common job shape."""
        raise NotImplementedError

    def close(self) -> None:
        """Release any source resources."""
