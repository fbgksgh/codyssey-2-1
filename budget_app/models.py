
from dataclasses import dataclass, asdict
import uuid


@dataclass
class Transaction:
    id: str
    type: str
    date: str
    amount: int
    category: str
    memo: str = ""
    tags: str = ""

    @classmethod
    def create(cls, transaction_type, date, amount, category, memo="", tags=""):
        return cls(
            id=uuid.uuid4().hex[:12],
            type=transaction_type,
            date=date,
            amount=amount,
            category=category,
            memo=memo,
            tags=tags
        )

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**data)


@dataclass
class Budget:
    month: str
    amount: int

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**data)
