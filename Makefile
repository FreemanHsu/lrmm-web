# Keep the commands usable separately. The default goal never changes local state.
.PHONY: help setup assets build dev stop test test-client test-server vet check \
        test-acceptance test-integration test-e2e check-assets clean

help:
	@printf '%s\n' \
	  'make check             离线测试和 Go 静态检查，无需素材或数据库' \
	  'make test              仅运行前端、工具和 Go 单测' \
	  'make setup             安装 Python 开发依赖并构建 Go 服务' \
	  'make assets CLIENT_ROOT="/path/to/client"  从本地素材构建资源' \
	  'make build             构建 Go 服务' \
	  'make check-assets      核验资源、发布清单和扩展地图' \
	  'make dev / make stop   启动试玩服或停止试玩服' \
	  'make test-acceptance   离线验收工具单测' \
	  'make test-integration  在独立 test 库运行 Go 竞态测试' \
	  'make test-e2e          在独立 e2e 库运行 Chrome 双人回归' \
	  'make clean             清除本工作树的 Python 字节码和 Go 测试缓存'

setup:
	sh scripts/bootstrap.sh
	server/s1 build

export CLIENT_ROOT
assets:
	@test -n "$$CLIENT_ROOT" || { echo '请指定 CLIENT_ROOT，见 make help' >&2; exit 2; }
	.venv/bin/python -B scripts/assets.py --client-root "$$CLIENT_ROOT"

build:
	server/s1 build

dev:
	server/s1 demo

stop:
	server/s1 stop

test: test-client test-server

test-client:
	sh scripts/test.sh --quick
	python3 -B tests/integration/coverage/coverage.py

test-server:
	cd server && unset S1_TEST_DSN && go test ./...

vet:
	cd server && go vet ./...

check: test vet

test-acceptance:
	sh scripts/test.sh --acceptance

test-integration:
	@set -e; trap 'server/s1 stop test' EXIT; server/s1 test

test-e2e:
	@set -e; trap 'server/s1 stop e2e' EXIT; server/s1 browser

check-assets:
	.venv/bin/python -B scripts/assets.py --check
	server/contentctl check
	node server/world/v010/verify.cjs

clean:
	find scripts tools server tests -type f -path '*/__pycache__/*.pyc' -delete
	cd server && GOCACHE="$$PWD/../var/s1/buildcache" go clean -testcache
