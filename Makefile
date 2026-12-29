
SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c

PYTHON := python3
DATA_DIR := ./.scenario-data
EXPORT_FILE := ./exports/scenario.csv
LOG_FILE := ./logs/all.log

.PHONY: all clean

all: clean
	@mkdir -p logs exports
	@{ \
		echo "===== 용돈 기입장 테스트 시작 ====="; \
		echo "[1] 카테고리 추가"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) category add --name scenario_test; \
		echo "[2] 수입 및 지출 추가"; \
		printf '%s\n' 'income' '2026-11-01' 'allowance' '300000' '11월 용돈' '' | $(PYTHON) -m budget_app --data-dir $(DATA_DIR) add; \
		printf '%s\n' 'income' '2026-11-05' 'salary' '150000' '아르바이트' '' | $(PYTHON) -m budget_app --data-dir $(DATA_DIR) add; \
		printf '%s\n' 'expense' '2026-11-10' 'food' '10000' '점심 식사' '' | $(PYTHON) -m budget_app --data-dir $(DATA_DIR) add; \
		printf '%s\n' 'expense' '2026-11-12' 'scenario_test' '5000' '테스트 지출' '' | $(PYTHON) -m budget_app --data-dir $(DATA_DIR) add; \
		echo "[3] 전체 내역 조회"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) list; \
		echo "[4] 조건별 검색"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) search --category food; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) search --type expense; \
		echo "[5] 거래 내역 수정"; \
		LIST_OUTPUT=$$($(PYTHON) -m budget_app --data-dir $(DATA_DIR) list); \
		UPDATE_ID=$$(printf '%s\n' "$$LIST_OUTPUT" | awk '$$1 == "2026-11-10" {print $$5; exit}'); \
		test -n "$$UPDATE_ID"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) update --id "$$UPDATE_ID" --amount 12000 --memo "수정된 점심 식사"; \
		echo "[6] 월별 요약"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) summary --month 2026-11 --top 3; \
		echo "[7] 예산 설정"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) budget set --month 2026-11 --amount 100000; \
		echo "[8] 카테고리 조회"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) category list; \
		echo "[9] CSV 내보내기"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) export --out $(EXPORT_FILE) --month 2026-11; \
		echo "[10] CSV 가져오기"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) import --from $(EXPORT_FILE); \
		echo "[11] 테스트 거래 삭제"; \
		LIST_OUTPUT=$$($(PYTHON) -m budget_app --data-dir $(DATA_DIR) list); \
		IDS=$$(printf '%s\n' "$$LIST_OUTPUT" | awk '$$1 ~ /^[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$$/ {print $$5}'); \
		for id in $$IDS; do \
			$(PYTHON) -m budget_app --data-dir $(DATA_DIR) delete --id "$$id"; \
		done; \
		echo "[12] 테스트 카테고리 삭제"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) category remove --name scenario_test; \
		echo "[13] 최종 데이터 확인"; \
		$(PYTHON) -m budget_app --data-dir $(DATA_DIR) list; \
		echo "===== 테스트 완료 ====="; \
	} 2>&1 | tee $(LOG_FILE)

clean:
	rm -rf $(DATA_DIR)
	rm -f $(EXPORT_FILE)

