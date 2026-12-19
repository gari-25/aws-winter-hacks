
from dataclasses import dataclass, field, asdict
from typing import List


# Stores information about one wedding guest
@dataclass
class Guest:
    id: str
    name: str
    familyId: str
    isElderly: bool
    wheelchairRequired: bool
    avoidDraft: bool
    mustSeparateFrom: List[str] = field(default_factory=list)


# Stores information about one seating table
@dataclass
class Table:
    id: str
    capacity: int
    zone: str
    wheelchairSpaces: int


# Stores the seating preferences
@dataclass
class Preferences:
    keepFamiliesTogether: bool = True


# Stores the complete allocation request
@dataclass
class AllocationRequest:
    guests: List[Guest]
    tables: List[Table]
    preferences: Preferences = field(default_factory=Preferences)


# Stores the assignment of guests to one table
@dataclass
class Assignment:
    tableId: str
    guestIds: List[str]


# Stores the final seating allocation result
@dataclass
class AllocationResult:
    status: str
    assignments: List[Assignment] = field(default_factory=list)
    unassignedGuests: List[str] = field(default_factory=list)
    constraintViolations: List[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)
