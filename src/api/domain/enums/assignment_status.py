from enum import IntEnum


class AssignmentStatus(IntEnum):
    TENTATIVE = 1
    ONGOING = 2
    SWAPPED = 3
    CANCELLED = 4