PYTHON ?= python

.PHONY: eval eval-public campaign-validate campaign-quality campaign-hash-check rig-simulate feature-test residual-test test-s15 mule-demo mule-demo-clean test-backend test-mysql lint test-front test-firmware ci-local docs-status gateway-up edge-up edge-down edge-status edge-logs edge-preflight edge-backup edge-storage cloud-up preflight demo-reset save-demo-images load-explain

test-backend:
	$(PYTHON) manage.py migrate --noinput
	$(PYTHON) -m pytest api_tcc/tests simulators

test-mysql:
	USE_SQLITE=False $(PYTHON) manage.py migrate --noinput
	USE_SQLITE=False $(PYTHON) -m pytest api_tcc/tests/test_telemetria.py api_tcc/tests/test_health.py

lint:
	$(PYTHON) -m compileall -q api_tcc setup simulators scripts
	$(PYTHON) -m pytest --collect-only -q

test-front:
	cd frontend-next && npm ci && npm run lint && npm run type-check && npm run build

test-firmware:
	cd firmware && python -m pip install platformio==6.1.16 && copy /Y include\\secrets.example.h include\\secrets.h && pio run -e esp32dev && pio test -e native

docs-status:
	$(PYTHON) scripts/check_docs_status.py

ci-local: lint test-backend test-front docs-status

eval:
	$(PYTHON) -m ml.eval.run

eval-public:
	$(PYTHON) -m ml.eval.public_dataset $(PUBLIC_DATASET_ARGS)

campaign-validate:
	$(PYTHON) -m ml.campaign data/campaign/manifest.json

campaign-quality:
	$(PYTHON) -m ml.campaign data/campaign/manifest.json --quality

campaign-hash-check:
	$(PYTHON) -m ml.campaign data/campaign/manifest.json --hash-check

rig-simulate:
	$(PYTHON) -m ml.rig --seed 42 --output data/rig/reports/latest.json

test-s15:
	$(PYTHON) -m pytest tests/test_s15_data_foundation.py

feature-test:
	$(PYTHON) -m pytest tests/test_s15_features_residual.py -q

residual-test:
	$(PYTHON) -m pytest tests/test_s15_features_residual.py -q

mule-demo:
	powershell -ExecutionPolicy Bypass -File scripts/mule_demo.ps1

mule-demo-clean:
	docker compose -p fieldnode-s7 -f docker-compose.mule.yml down -v

gateway-up:
	@test -f .env || (echo 'Crie .env a partir de .env.example; nenhum segredo será criado automaticamente.' && exit 1)
	docker compose up -d --build
	docker compose exec -T web python manage.py migrate --noinput
	./scripts/preflight.sh

edge-up:
	@test -f .env || (echo 'Crie .env a partir de .env.example e defina NODE_ROLE=edge e NODE_ID.' && exit 1)
	docker compose -f docker-compose.yml -f docker-compose.edge.yml --profile edge up -d --build
	docker compose -f docker-compose.yml -f docker-compose.edge.yml --profile edge exec -T web python manage.py migrate --noinput

edge-down:
	docker compose -f docker-compose.yml -f docker-compose.edge.yml --profile edge down

edge-status:
	docker compose -f docker-compose.yml -f docker-compose.edge.yml --profile edge ps

edge-logs:
	docker compose -f docker-compose.yml -f docker-compose.edge.yml --profile edge logs --tail=200

edge-preflight:
	./scripts/preflight.sh

edge-backup:
	./scripts/edge_backup.sh

edge-storage:
	./scripts/edge_storage_guard.sh

preflight:
	./scripts/preflight.sh

demo-reset:
	./scripts/demo_reset.sh

save-demo-images:
	./scripts/save_demo_images.sh

load-explain:
	$(PYTHON) scripts/load/explain_queries.py

cloud-up:
	./scripts/cloud_up.sh
