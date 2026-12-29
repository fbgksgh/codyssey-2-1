
import argparse
import sys
import calendar

from .repository import JsonlRepository
from .services import (
    BudgetService,
    AppError,
    validate_date,
    validate_month,
    validate_amount
)


def ask_input(message, validator=None):
    while True:
        value = input(message).strip()

        if validator is None:
            return value

        try:
            return validator(value)
        except AppError as exc:
            print(f"입력 오류: {exc}")


def build_parser():

    parser = argparse.ArgumentParser(
        prog="python -m budget_app",
        description="개인 가계부 관리 프로그램"
    )

    parser.add_argument(
        "--data-dir",
        default="./data",
        help="데이터 저장 폴더 (기본값: ./data)"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    # 거래 추가
    subparsers.add_parser(
        "add",
        help="대화형으로 거래 추가"
    )

    # 목록 조회
    list_parser = subparsers.add_parser(
        "list",
        help="거래 목록 조회"
    )

    list_parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="출력할 거래 개수"
    )

    # 검색
    search_parser = subparsers.add_parser(
        "search",
        help="거래 검색"
    )

    search_parser.add_argument("--from", dest="from_date")
    search_parser.add_argument("--to", dest="to_date")
    search_parser.add_argument("--category")
    search_parser.add_argument(
        "--type",
        dest="transaction_type",
        choices=["income", "expense"]
    )
    search_parser.add_argument("--q", help="메모 검색")
    search_parser.add_argument("--tag")

    # 수정
    update_parser = subparsers.add_parser(
        "update",
        help="거래 수정 (옵션 방식)"
    )

    update_parser.add_argument("--id", required=True)
    update_parser.add_argument("--date")
    update_parser.add_argument(
        "--type",
        dest="transaction_type",
        choices=["income", "expense"]
    )
    update_parser.add_argument("--category")
    update_parser.add_argument("--amount", type=int)
    update_parser.add_argument("--memo")
    update_parser.add_argument("--tags")

    # 삭제
    delete_parser = subparsers.add_parser(
        "delete",
        help="거래 삭제"
    )

    delete_parser.add_argument("--id", required=True)

    # 월별 요약
    summary_parser = subparsers.add_parser(
        "summary",
        help="월별 가계부 요약"
    )

    summary_parser.add_argument("--month", required=True)
    summary_parser.add_argument(
        "--top",
        type=int,
        default=5
    )

    # 예산
    budget_parser = subparsers.add_parser(
        "budget",
        help="예산 관리"
    )

    budget_sub = budget_parser.add_subparsers(
        dest="budget_command",
        required=True
    )

    budget_set = budget_sub.add_parser("set")
    budget_set.add_argument("--month", required=True)
    budget_set.add_argument("--amount", required=True, type=int)

    # 카테고리
    category_parser = subparsers.add_parser(
        "category",
        help="카테고리 관리"
    )

    category_sub = category_parser.add_subparsers(
        dest="category_command",
        required=True
    )

    category_add = category_sub.add_parser("add")
    category_add.add_argument("--name", required=True)

    category_sub.add_parser("list")

    category_remove = category_sub.add_parser("remove")
    category_remove.add_argument("--name", required=True)

    # CSV 가져오기
    import_parser = subparsers.add_parser(
        "import",
        help="CSV 거래 가져오기"
    )

    import_parser.add_argument(
        "--from",
        dest="source",
        required=True
    )

    # CSV 내보내기
    export_parser = subparsers.add_parser(
        "export",
        help="CSV 거래 내보내기"
    )

    export_parser.add_argument("--out", required=True)
    export_parser.add_argument("--month")
    export_parser.add_argument("--from", dest="from_date")
    export_parser.add_argument("--to", dest="to_date")

    return parser


def print_transactions(transactions):

    if not transactions:
        print("거래 내역이 없습니다.")
        return

    print("\n날짜         타입       카테고리       금액       ID")
    print("-" * 75)

    for item in transactions:

        print(
            f"{item.date:<12} "
            f"{item.type:<10} "
            f"{item.category:<13} "
            f"{item.amount:>10,} "
            f"{item.id}"
        )

        if item.memo:
            print(f"  메모: {item.memo}")

        if item.tags:
            print(f"  태그: {item.tags}")


def main():

    parser = build_parser()
    args = parser.parse_args()

    try:

        repository = JsonlRepository(args.data_dir)
        service = BudgetService(repository)

        # 거래 추가
        if args.command == "add":

            print("\n[거래 추가]")

            transaction_type = ask_input(
                "타입 (income/expense): "
            )

            while transaction_type not in ["income", "expense"]:
                print("income 또는 expense를 입력하세요.")
                transaction_type = ask_input("타입: ")

            transaction_date = ask_input(
                "날짜 (YYYY-MM-DD): ",
                validate_date
            )

            print("등록된 카테고리:", repository.get_categories())

            category = ask_input("카테고리: ")

            while category not in repository.get_categories():
                print("등록되지 않은 카테고리입니다.")
                print("category add 명령으로 먼저 등록할 수 있습니다.")
                category = ask_input("카테고리: ")

            amount = ask_input(
                "금액: ",
                validate_amount
            )

            memo = ask_input("메모 (없으면 Enter): ")
            tags = ask_input("태그 (쉼표로 구분, 없으면 Enter): ")

            item = service.add_transaction(
                transaction_type,
                transaction_date,
                amount,
                category,
                memo,
                tags
            )

            print("\n거래 저장 완료!")
            print("생성된 ID:", item.id)

        # 목록 조회
        elif args.command == "list":

            transactions = service.list_transactions(args.limit)
            print_transactions(transactions)

        # 검색
        elif args.command == "search":

            filters = {
                "from_date": args.from_date,
                "to_date": args.to_date,
                "category": args.category,
                "transaction_type": args.transaction_type,
                "query": args.q,
                "tag": args.tag
            }

            transactions = service.search_transactions(**filters)
            print_transactions(transactions)

        # 수정
        elif args.command == "update":

            changes = {
                "date": args.date,
                "type": args.transaction_type,
                "category": args.category,
                "amount": args.amount,
                "memo": args.memo,
                "tags": args.tags
            }

            item = service.update_transaction(args.id, changes)

            print("거래 수정 완료:", item.id)

        # 삭제
        elif args.command == "delete":

            service.delete_transaction(args.id)
            print("거래 삭제 완료:", args.id)

        # 월별 요약
        elif args.command == "summary":

            result = service.summary(args.month, args.top)

            if result is None:
                print(f"{args.month}: 데이터 없음")

            else:
                print(f"\n[{args.month} 월별 요약]")
                print(f"총 수입: {result['income']:,}원")
                print(f"총 지출: {result['expense']:,}원")
                print(f"잔액: {result['balance']:,}원")

                print("\n카테고리별 지출 TOP")

                if result["top"]:
                    for name, amount in result["top"]:
                        print(f"{name}: {amount:,}원")
                else:
                    print("지출 데이터 없음")

                if result["budget"] is not None:

                    budget = result["budget"]
                    rate = result["expense"] / budget * 100

                    print(f"\n월 예산: {budget:,}원")
                    print(f"예산 사용률: {rate:.1f}%")

                    if result["expense"] > budget:
                        print("경고: 월 예산을 초과했습니다.")
                    else:
                        print("예산 범위 내에서 사용 중입니다.")

        # 예산 설정
        elif args.command == "budget":

            budget = service.set_budget(
                args.month,
                args.amount
            )

            print(
                f"{budget.month} 예산을 "
                f"{budget.amount:,}원으로 저장했습니다."
            )

        # 카테고리
        elif args.command == "category":

            if args.category_command == "add":

                service.add_category(args.name)
                print("카테고리 추가 완료:", args.name)

            elif args.category_command == "list":

                print("\n[카테고리 목록]")

                for name in repository.get_categories():
                    print("-", name)

            elif args.category_command == "remove":

                service.remove_category(args.name)
                print("카테고리 삭제 완료:", args.name)

        # CSV 가져오기
        elif args.command == "import":

            count = service.import_csv(args.source)
            print(f"{count}건의 거래를 가져왔습니다.")

        # CSV 내보내기
        elif args.command == "export":

            if args.month:

                if args.from_date or args.to_date:
                    raise AppError(
                        "--month와 --from/--to는 함께 사용할 수 없습니다."
                    )

                try:
                    from datetime import datetime

                    validate_month(args.month)
                    month = datetime.strptime(args.month, "%Y-%m")
                    last_day = calendar.monthrange(
                        month.year, month.month
                    )[1]

                    filters = {
                        "from_date": args.month + "-01",
                        "to_date": f"{args.month}-{last_day:02d}"
                    }

                except ValueError:
                    raise AppError("월은 YYYY-MM 형식으로 입력하세요.")

            else:

                if not args.from_date or not args.to_date:
                    raise AppError(
                        "--month 또는 --from과 --to를 입력해야 합니다."
                    )

                filters = {
                    "from_date": args.from_date,
                    "to_date": args.to_date
                }

            count = service.export_csv(args.out, filters)

            print(f"{count}건의 거래를 CSV로 저장했습니다.")

        return 0

    except AppError as exc:

        print(f"\n오류: {exc}", file=sys.stderr)
        print(
            "해결 방법: 입력값과 명령어 옵션을 확인하세요.",
            file=sys.stderr
        )

        return 1

    except KeyboardInterrupt:

        print("\n사용자가 프로그램을 종료했습니다.")
        return 130

    except (OSError, ValueError, KeyError, TypeError) as exc:

        print(f"\n오류: 데이터를 처리할 수 없습니다. {exc}", file=sys.stderr)
        print(
            "해결 방법: 저장 파일과 입력값을 확인하세요.",
            file=sys.stderr
        )

        return 1


if __name__ == "__main__":
    sys.exit(main())
