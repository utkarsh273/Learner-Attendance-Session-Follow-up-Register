from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator


@dataclass
class Attendance:
    attendance_id: int
    batch_id: int
    learner_id: int
    session_id: int
    attendance_date: str
    attendance_status: str

    @classmethod
    def from_row(cls, row: tuple) -> Attendance:
        """Creates a model instance from a database row.

        Args:
            row (tuple): Value for row.

        Returns:
            Attendance: An instance of the model populated from the database row.
        """
        return cls(
            attendance_id=row[0],
            batch_id=row[1],
            learner_id=row[2],
            session_id=row[3],
            attendance_date=row[4],
            attendance_status=row[5],
        )

    def __iter__(self) -> Iterator[object]:
        """Provides attendance columns in their legacy database order."""
        return iter((self.attendance_id, self.batch_id, self.learner_id,
                     self.session_id, self.attendance_date,
                     self.attendance_status))

    def __getitem__(self, index: int) -> object:
        """Supports legacy index-based consumers during the model migration."""
        return tuple(self)[index]

    def __len__(self) -> int:
        """Returns the number of attendance fields in legacy row order."""
        return 6
