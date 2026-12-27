.PHONY: check test install verify-install coverage bench sbom telemetry

export PYTHONDONTWRITEBYTECODE := 1
export PYTHONPYCACHEPREFIX := /tmp/beonux-ai-pycache
DESTDIR ?=
PLUGINS := $(DESTDIR)/usr/lib/beonux-shell/PLUGINS

check:
	@python3 scripts/check-diagrams.py
	@python3 scripts/check-readme.py
	@bash -n etc/profile.d/95-beonux-ai-env.sh
	@python3 -m py_compile usr/bin/beonux-assist scripts/*.py fuzz/*.py
	@bash -n scripts/bench.sh PKGBUILD
	@python3 -m json.tool shell/PLUGINS/BeonuxAI/plugin.json >/dev/null
	@echo "[check] beonux-ai checks passed."

test: check
	@python3 -m unittest discover -s tests -v
	@$(MAKE) verify-install

install:
	@install -d "$(DESTDIR)/usr/bin" "$(DESTDIR)/usr/lib/systemd/user" "$(DESTDIR)/usr/share/applications" "$(DESTDIR)/etc/profile.d" "$(PLUGINS)/BeonuxAI"
	@install -m0755 usr/bin/beonux-assist "$(DESTDIR)/usr/bin/"
	@install -m0644 usr/lib/systemd/user/beonux-ai.service "$(DESTDIR)/usr/lib/systemd/user/"
	@install -m0644 usr/share/applications/beonux-ai-setup.desktop "$(DESTDIR)/usr/share/applications/"
	@install -m0644 etc/profile.d/95-beonux-ai-env.sh "$(DESTDIR)/etc/profile.d/"
	@install -m0644 shell/PLUGINS/BeonuxAI/* "$(PLUGINS)/BeonuxAI/"

verify-install:
	@stage="$$(mktemp -d)" && trap 'rm -rf "$$stage"' EXIT && \
		$(MAKE) install DESTDIR="$$stage" >/dev/null && \
		test -x "$$stage/usr/bin/beonux-assist" && \
		test -s "$$stage/usr/lib/systemd/user/beonux-ai.service" && \
		test -s "$$stage/usr/share/applications/beonux-ai-setup.desktop" && \
		test -s "$$stage/etc/profile.d/95-beonux-ai-env.sh" && \
		test -s "$$stage/usr/lib/beonux-shell/PLUGINS/BeonuxAI/plugin.json" && \
		test "$$(find "$$stage" -type f | wc -l | tr -d ' ')" = 7 && \
		echo "[verify-install] Staged install verified."

coverage:
	@python3 scripts/coverage.py

bench:
	@bash scripts/bench.sh

sbom:
	@python3 scripts/sbom.py --verify

telemetry:
	@python3 scripts/observability.py
