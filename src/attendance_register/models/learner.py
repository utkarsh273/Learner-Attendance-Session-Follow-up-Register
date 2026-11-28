from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

@dataclass
class Learner:
    learner_id:int
    name:str
    email: str | None
    contact: str | None
    batch_id: int | None
    withdrawal_date: str | None
    learner_status:str

    @classmethod
    def from_row(cls, row: tuple) -> Learner:
        """Creates a model instance from a database row.

        Args:
            row (tuple): Value for row.

        Returns:
            Learner: An instance of the model populated from the database row.
        """
        return cls(
            learner_id=row[0],
            name=row[1],
            email=row[2],
            contact=row[3],
            batch_id=row[4],
            withdrawal_date=row[5],
            learner_status=row[6],
        )

    def __iter__(self) -> Iterator[object]:
        """Provides the legacy database-column order for existing table views."""
        return iter((self.learner_id, self.name, self.email, self.contact,
                     self.batch_id, self.withdrawal_date, self.learner_status))

    def __getitem__(self, index: int) -> object:
        """Supports legacy index-based consumers during the model migration."""
        return tuple(self)[index]

    def __len__(self) -> int:
        """Returns the number of learner fields in the legacy row order."""
        return 7
