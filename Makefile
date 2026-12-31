.PHONY: check test install verify-install coverage bench sbom telemetry complexity

export PYTHONDONTWRITEBYTECODE := 1
export PYTHONPYCACHEPREFIX := /tmp/beonux-ai-pycache
DESTDIR ?=
PLUGINS := $(DESTDIR)/usr/lib/beonux-shell/PLUGINS

check:
	@python3 scripts/check-diagrams.py
	@python3 scripts/check-readme.py
	@python3 scripts/check-name.py
	@python3 scripts/check_names.py
	@python3 -I scripts/check_links.py
	@python3 -I scripts/check_versions.py
	@python3 -m py_compile usr/bin/beonux-assist usr/bin/beonux-agent usr/lib/beonux-ai/beonux_agent/*.py scripts/*.py fuzz/*.py
	@bash -n scripts/bench.sh PKGBUILD
	@python3 -m json.tool shell/PLUGINS/BeonuxAI/plugin.json >/dev/null
	@python3 -m json.tool shell/PLUGINS/BeonuxAI/translations/fr.json >/dev/null
	@echo "[check] beonux-ai checks passed."

test: check
	@python3 -m unittest discover -s tests -v
	@$(MAKE) verify-install

install:
	@install -d "$(DESTDIR)/usr/bin" "$(DESTDIR)/usr/lib/systemd/user" "$(DESTDIR)/usr/share/applications" "$(DESTDIR)/usr/share/beonux/ai" "$(DESTDIR)/usr/lib/beonux-ai/beonux_agent" "$(PLUGINS)/BeonuxAI"
	@install -m0755 usr/bin/beonux-assist usr/bin/beonux-agent "$(DESTDIR)/usr/bin/"
	@install -m0644 usr/lib/beonux-ai/beonux_agent/*.py "$(DESTDIR)/usr/lib/beonux-ai/beonux_agent/"
	@install -m0644 usr/lib/systemd/user/beonux-ai.service "$(DESTDIR)/usr/lib/systemd/user/"
	@install -m0644 usr/share/applications/beonux-ai-setup.desktop "$(DESTDIR)/usr/share/applications/"
	@install -m0644 shell/PLUGINS/BeonuxAI/*.* "$(PLUGINS)/BeonuxAI/"
	@install -m0644 usr/share/beonux/ai/help.json "$(DESTDIR)/usr/share/beonux/ai/"
	@install -d "$(PLUGINS)/BeonuxAI/translations"
	@install -m0644 shell/PLUGINS/BeonuxAI/translations/*.json "$(PLUGINS)/BeonuxAI/translations/"

verify-install:
	@stage="$$(mktemp -d)" && trap 'rm -rf "$$stage"' EXIT && \
		$(MAKE) install DESTDIR="$$stage" >/dev/null && \
		test -x "$$stage/usr/bin/beonux-assist" && \
		echo '{"jsonrpc": "2.0", "id": 1, "method": "ping"}' | python3 -IB "$$stage/usr/bin/beonux-agent" | grep -q '"result"' && \
		test -s "$$stage/usr/lib/systemd/user/beonux-ai.service" && \
		test -s "$$stage/usr/share/applications/beonux-ai-setup.desktop" && \
		test -s "$$stage/usr/share/beonux/ai/help.json" && \
		test -s "$$stage/usr/lib/beonux-shell/PLUGINS/BeonuxAI/plugin.json" && \
		test "$$(find "$$stage" -type f | wc -l | tr -d ' ')" = 15 && \
		echo "[verify-install] Staged install verified."

coverage:
	@python3 scripts/coverage.py

bench:
	@bash scripts/bench.sh

sbom:
	@python3 scripts/sbom.py --verify

telemetry:
	@python3 scripts/observability.py

# It needs rust-code-analysis-cli 0.0.25.
complexity:
	@python3 -I scripts/complexity_check.py
