
from collections import defaultdict
from datetime import date
from functools import wraps
import csv
import heapq
import re
import time

from .models import Transaction, Budget


class AppError(Exception):
    """사용자에게 보여줄 프로그램 오류"""


# 데코레이터: 함수 실행 시간 기록
def log_execution(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()

        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            print(f"[실행 기록] {func.__name__}: {elapsed:.4f}초")

    return wrapper


# 날짜 검증
def validate_date(value):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError

        date.fromisoformat(value)

    except ValueError:
        raise AppError("날짜는 YYYY-MM-DD 형식으로 입력하세요.")

    return value


# 월 검증
def validate_month(value):
    try:
        if not re.fullmatch(r"\d{4}-\d{2}", value):
            raise ValueError

        date.fromisoformat(value + "-01")

    except ValueError:
        raise AppError("월은 YYYY-MM 형식으로 입력하세요.")

    return value


# 금액 검증
def validate_amount(value):
    try:
        amount = int(value)
    except (ValueError, TypeError):
        raise AppError("금액은 1 이상의 정수로 입력하세요.")

    if amount <= 0:
        raise AppError("금액은 0보다 큰 양수여야 합니다.")

    return amount


class BudgetService:

    def __init__(self, repository):
        self.repository = repository

    # 카테고리 확인
    def check_category(self, category):
        if category not in self.repository.get_categories():
            raise AppError(
                f"'{category}' 카테고리가 없습니다. "
                "category add로 먼저 등록하세요."
            )

    # 거래 추가
    @log_execution
    def add_transaction(self, transaction_type, transaction_date,
                        amount, category, memo="", tags=""):

        if transaction_type not in ["income", "expense"]:
            raise AppError("type은 income 또는 expense만 가능합니다.")

        validate_date(transaction_date)
        amount = validate_amount(amount)
        self.check_category(category)

        transaction = Transaction.create(
            transaction_type,
            transaction_date,
            amount,
            category,
            memo,
            tags
        )

        self.repository.save_transaction(transaction)

        return transaction

    # 조건 검색
    def matches(self, item, filters):

        if filters.get("from_date") and item.date < filters["from_date"]:
            return False

        if filters.get("to_date") and item.date > filters["to_date"]:
            return False

        if filters.get("category") and item.category != filters["category"]:
            return False

        if filters.get("transaction_type") and item.type != filters["transaction_type"]:
            return False

        if filters.get("query") and filters["query"].lower() not in item.memo.lower():
            return False

        if filters.get("tag"):
            tags = [tag.strip().lower() for tag in item.tags.split(",")]

            if filters["tag"].lower() not in tags:
                return False

        return True

    # 최신 거래 목록
    @log_execution
    def list_transactions(self, limit=10):

        if limit < 1:
            raise AppError("--limit은 1 이상이어야 합니다.")

        return heapq.nlargest(
            limit,
            self.repository.iter_transactions(),
            key=lambda item: (item.date, item.id)
        )

    # 검색
    @log_execution
    def search_transactions(self, **filters):

        start = filters.get("from_date")
        end = filters.get("to_date")

        if start:
            validate_date(start)

        if end:
            validate_date(end)

        if start and end and start > end:
            raise AppError("--from 날짜가 --to 날짜보다 늦을 수 없습니다.")

        transaction_type = filters.get("transaction_type")

        if transaction_type not in (None, "income", "expense"):
            raise AppError("--type은 income 또는 expense만 가능합니다.")

        results = (
            item
            for item in self.repository.iter_transactions()
            if self.matches(item, filters)
        )

        return sorted(
            results,
            key=lambda item: (item.date, item.id),
            reverse=True
        )

    # 거래 수정
    @log_execution
    def update_transaction(self, transaction_id, changes):

        allowed = {
            "date", "type", "category",
            "amount", "memo", "tags"
        }

        changes = {
            key: value
            for key, value in changes.items()
            if value is not None
        }

        if not changes:
            raise AppError("수정할 항목을 입력하세요.")

        if not set(changes).issubset(allowed):
            raise AppError("수정할 수 없는 항목입니다.")

        if "date" in changes:
            validate_date(changes["date"])

        if "type" in changes:
            if changes["type"] not in ["income", "expense"]:
                raise AppError("type은 income 또는 expense만 가능합니다.")

        if "amount" in changes:
            changes["amount"] = validate_amount(changes["amount"])

        if "category" in changes:
            self.check_category(changes["category"])

        transactions = list(self.repository.iter_transactions())

        for item in transactions:
            if item.id == transaction_id:

                for key, value in changes.items():
                    setattr(item, key, value)

                self.repository.save_transactions(transactions)

                return item

        raise AppError(f"ID '{transaction_id}' 거래를 찾을 수 없습니다.")

    # 거래 삭제
    @log_execution
    def delete_transaction(self, transaction_id):

        transactions = list(self.repository.iter_transactions())

        remaining = [
            item for item in transactions
            if item.id != transaction_id
        ]

        if len(transactions) == len(remaining):
            raise AppError(f"ID '{transaction_id}' 거래를 찾을 수 없습니다.")

        self.repository.save_transactions(remaining)

    # 월별 요약
    @log_execution
    def summary(self, month, top=5):

        validate_month(month)

        if top < 1:
            raise AppError("--top은 1 이상이어야 합니다.")

        transactions = [
            item for item in self.repository.iter_transactions()
            if item.date.startswith(month)
        ]

        if not transactions:
            return None

        income = sum(
            item.amount for item in transactions
            if item.type == "income"
        )

        expense = sum(
            item.amount for item in transactions
            if item.type == "expense"
        )

        category_expenses = defaultdict(int)

        for item in transactions:
            if item.type == "expense":
                category_expenses[item.category] += item.amount

        top_categories = sorted(
            category_expenses.items(),
            key=lambda item: item[1],
            reverse=True
        )[:top]

        budget = next(
            (item.amount for item in self.repository.iter_budgets()
             if item.month == month),
            None
        )

        return {
            "income": income,
            "expense": expense,
            "balance": income - expense,
            "top": top_categories,
            "budget": budget
        }

    # 예산 설정
    @log_execution
    def set_budget(self, month, amount):

        validate_month(month)
        amount = validate_amount(amount)

        budgets = list(self.repository.iter_budgets())

        for item in budgets:
            if item.month == month:
                item.amount = amount
                self.repository.save_budgets(budgets)
                return item

        budget = Budget(month, amount)
        budgets.append(budget)

        self.repository.save_budgets(budgets)

        return budget

    # 카테고리 추가
    def add_category(self, name):

        name = name.strip()

        if not name:
            raise AppError("카테고리 이름을 입력하세요.")

        categories = self.repository.get_categories()

        if name in categories:
            raise AppError("이미 존재하는 카테고리입니다.")

        categories.append(name)
        self.repository.save_categories(categories)

    # 카테고리 삭제
    def remove_category(self, name):

        categories = self.repository.get_categories()

        if name not in categories:
            raise AppError("존재하지 않는 카테고리입니다.")

        for item in self.repository.iter_transactions():
            if item.category == name:
                raise AppError(
                    "해당 카테고리를 사용하는 거래가 있어 삭제할 수 없습니다."
                )

        categories.remove(name)
        self.repository.save_categories(categories)

    # CSV 가져오기
    @log_execution
    def import_csv(self, file_path):

        imported = []
        categories = self.repository.get_categories()

        try:
            with open(file_path, "r", encoding="utf-8-sig", newline="") as file:

                reader = csv.DictReader(file)

                required = {"date", "type", "category", "amount"}

                if not reader.fieldnames or not required.issubset(reader.fieldnames):
                    raise AppError(
                        "CSV에 date,type,category,amount 헤더가 필요합니다."
                    )

                for line_number, row in enumerate(reader, start=2):

                    try:
                        transaction_type = row["type"].strip()
                        transaction_date = validate_date(row["date"].strip())
                        amount = validate_amount(row["amount"])
                        category = row["category"].strip()

                        if transaction_type not in ["income", "expense"]:
                            raise AppError("type은 income 또는 expense여야 합니다.")

                        if category not in categories:
                            raise AppError(f"등록되지 않은 카테고리: {category}")

                        imported.append(
                            Transaction.create(
                                transaction_type,
                                transaction_date,
                                amount,
                                category,
                                row.get("memo") or "",
                                row.get("tags") or ""
                            )
                        )

                    except (AppError, AttributeError, KeyError) as exc:
                        raise AppError(
                            f"CSV {line_number}번째 줄 오류: {exc}"
                        ) from exc

        except FileNotFoundError:
            raise AppError("CSV 파일을 찾을 수 없습니다.")

        # 모든 행 검증 후 저장
        for item in imported:
            self.repository.save_transaction(item)

        return len(imported)

    # CSV 내보내기
    @log_execution
    def export_csv(self, file_path, filters):

        results = self.search_transactions(**filters)

        try:
            with open(file_path, "w", encoding="utf-8-sig", newline="") as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=[
                        "date", "type", "category",
                        "amount", "memo", "tags"
                    ]
                )

                writer.writeheader()

                for item in results:
                    writer.writerow({
                        "date": item.date,
                        "type": item.type,
                        "category": item.category,
                        "amount": item.amount,
                        "memo": item.memo,
                        "tags": item.tags
                    })

        except OSError as exc:
            raise AppError(f"CSV 저장 실패: {exc}") from exc

        return len(results)
