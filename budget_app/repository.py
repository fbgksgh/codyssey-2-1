
import json
import os
import tempfile
from pathlib import Path

from .models import Transaction, Budget


DEFAULT_CATEGORIES = [
    "food",
    "transport",
    "rent",
    "shopping",
    "health",
    "salary",
    "allowance",
    "etc"
]


class JsonlRepository:

    
    def __init__(self, data_dir="./data"):
        self.data_dir = Path(data_dir)

        self.transactions_file = self.data_dir / "transactions.jsonl"
        self.categories_file = self.data_dir / "categories.jsonl"
        self.budgets_file = self.data_dir / "budgets.jsonl"

        self.initialize()

    def initialize(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.transactions_file.touch(exist_ok=True)
        self.budgets_file.touch(exist_ok=True)

        if not self.categories_file.exists() or self.categories_file.stat().st_size == 0:
            self.save_categories(DEFAULT_CATEGORIES)

    def read_jsonl(self, file_path):
        if not file_path.exists():
            return

        with file_path.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue

                try:
                    yield json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"{file_path.name} 파일의 {line_number}번째 줄에 오류가 있습니다."
                    ) from exc

    def write_jsonl(self, file_path, data):
        file_path.parent.mkdir(parents=True, exist_ok=True)

        fd, temp_name = tempfile.mkstemp(
            dir=file_path.parent,
            prefix=file_path.name,
            suffix=".tmp"
        )

        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                for item in data:
                    file.write(
                        json.dumps(item, ensure_ascii=False) + "\n"
                    )

                file.flush()
                os.fsync(file.fileno())

            os.replace(temp_name, file_path)

        except Exception:
            if os.path.exists(temp_name):
                os.remove(temp_name)
            raise

    # 거래 내역 조회
    def iter_transactions(self):
        for data in self.read_jsonl(self.transactions_file):
            yield Transaction.from_dict(data)

    # 거래 내역 추가
    def save_transaction(self, transaction):
        with self.transactions_file.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(transaction.to_dict(), ensure_ascii=False) + "\n"
            )

    # 거래 내역 전체 저장
    def save_transactions(self, transactions):
        self.write_jsonl(
            self.transactions_file,
            (item.to_dict() for item in transactions)
        )

    # 카테고리 조회
    def get_categories(self):
        return [
            data["name"]
            for data in self.read_jsonl(self.categories_file)
        ]

    # 카테고리 저장
    def save_categories(self, categories):
        self.write_jsonl(
            self.categories_file,
            ({"name": name} for name in categories)
        )

    # 예산 조회
    def iter_budgets(self):
        for data in self.read_jsonl(self.budgets_file):
            yield Budget.from_dict(data)

    # 예산 저장
    def save_budgets(self, budgets):
        self.write_jsonl(
            self.budgets_file,
            (budget.to_dict() for budget in budgets)
        )
