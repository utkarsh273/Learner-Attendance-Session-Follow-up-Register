from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator


@dataclass
class FollowUp:
    followup_id: int
    learner_id: int
    batch_id: int
    absence_count: int
    last_attendance_status: str
    last_attendance_date: str | None
    followup_date: str
    followup_status: str
    followup_notes: str | None

    @classmethod
    def from_row(cls, row: tuple) -> FollowUp:
        """Creates a model instance from a database row.

        Args:
            row (tuple): Value for row.

        Returns:
            FollowUp: An instance of the model populated from the database row.
        """
        return cls(
            followup_id=row[0],
            learner_id=row[1],
            batch_id=row[2],
            absence_count=row[3],
            last_attendance_status=row[4],
            last_attendance_date=row[5],
            followup_date=row[6],
            followup_status=row[7],
            followup_notes=row[8],
        )

    def __iter__(self) -> Iterator[object]:
        """Provides follow-up columns in their legacy database order."""
        return iter((self.followup_id, self.learner_id, self.batch_id,
                     self.absence_count, self.last_attendance_status,
                     self.last_attendance_date, self.followup_date,
                     self.followup_status, self.followup_notes))

    def __getitem__(self, index: int) -> object:
        """Supports legacy index-based consumers during the model migration."""
        return tuple(self)[index]

    def __len__(self) -> int:
        """Returns the number of follow-up fields in legacy row order."""
        return 9


@dataclass
class FollowUpListItem:
    """A follow-up row enriched with the learner and batch display names."""

    followup_id: int
    learner_id: int
    learner_name: str
    batch_id: int
    batch_name: str
    absence_count: int
    last_attendance_status: str
    last_attendance_date: str | None
    followup_date: str
    followup_status: str
    followup_notes: str | None

    @classmethod
    def from_row(cls, row: tuple) -> FollowUpListItem:
        """Creates an enriched follow-up model from a joined database row."""
        return cls(*row)

    def __iter__(self) -> Iterator[object]:
        """Provides values in the follow-up list's display-column order."""
        return iter((self.followup_id, self.learner_id, self.learner_name,
                     self.batch_id, self.batch_name, self.absence_count,
                     self.last_attendance_status, self.last_attendance_date,
                     self.followup_date, self.followup_status,
                     self.followup_notes))

    def __getitem__(self, index: int) -> object:
        """Supports legacy index-based consumers during the model migration."""
        return tuple(self)[index]

    def __len__(self) -> int:
        """Returns the number of enriched follow-up list fields."""
        return 11
