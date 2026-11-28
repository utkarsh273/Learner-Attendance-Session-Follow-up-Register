from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator


@dataclass
class BatchAllocation:
    """One dated assignment of a learner to a batch."""

    allocation_id: int
    learner_id: int
    batch_id: int
    assigned_from: str
    assigned_to: str | None

    @classmethod
    def from_row(cls, row: tuple) -> BatchAllocation:
        """Creates a batch-allocation model from a database row."""
        return cls(*row)

    def __iter__(self) -> Iterator[object]:
        """Provides values in the database-column order for older consumers."""
        return iter((self.allocation_id, self.learner_id, self.batch_id,
                     self.assigned_from, self.assigned_to))

    def __getitem__(self, index: int) -> object:
        """Supports index-based consumers while they migrate to attributes."""
        return tuple(self)[index]

    def __len__(self) -> int:
        """Returns the number of allocation fields."""
        return 5
