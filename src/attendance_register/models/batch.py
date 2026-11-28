from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

@dataclass
class Batch:
    batch_id:int
    batch_name:str
    batch_timing: str | None
    start_date: str | None
    batch_status:str

    @classmethod
    def from_row(cls, row: tuple) -> Batch:
        """Creates a model instance from a database row.

        Args:
            row (tuple): Value for row.

        Returns:
            Batch: An instance of the model populated from the database row.
        """
        return cls(
            batch_id=row[0],
            batch_name=row[1],
            batch_timing=row[2],
            start_date=row[3],
            batch_status=row[4]
        )

    def __iter__(self) -> Iterator[object]:
        """Provides the legacy database-column order for existing table views."""
        return iter((self.batch_id, self.batch_name, self.batch_timing,
                     self.start_date, self.batch_status))

    def __getitem__(self, index: int) -> object:
        """Supports legacy index-based consumers during the model migration."""
        return tuple(self)[index]

    def __len__(self) -> int:
        """Returns the number of batch fields in the legacy row order."""
        return 5
