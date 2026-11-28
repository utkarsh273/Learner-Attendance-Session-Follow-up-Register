from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator


@dataclass
class Session:
    session_id: int
    batch_id: int
    session_timing: str
    session_start_date: str | None
    session_topic: str
    trainer_name: str | None
    session_status: str
    attendance_finalized: bool = False

    @classmethod
    def from_row(cls, row: tuple) -> Session:
        """Creates a model instance from a database row.

        Args:
            row (tuple): Value for row.

        Returns:
            Session: An instance of the model populated from the database row.
        """
        return cls(
            session_id=row[0],
            batch_id=row[1],
            session_timing=row[2],
            session_start_date=row[3],
            session_topic=row[4],
            trainer_name=row[5],
            session_status=row[6],
            attendance_finalized=bool(row[7]) if len(row) > 7 else False,
        )

    def __iter__(self) -> Iterator[object]:
        """Provides the selected session columns in their legacy order."""
        return iter((self.session_id, self.batch_id, self.session_timing,
                     self.session_start_date, self.session_topic,
                     self.trainer_name, self.session_status,
                     int(self.attendance_finalized)))

    def __getitem__(self, index: int) -> object:
        """Supports legacy index-based consumers during the model migration."""
        return tuple(self)[index]

    def __len__(self) -> int:
        """Returns the number of session fields in the legacy row order."""
        return 8
