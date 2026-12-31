.PHONY: check test test-package install uninstall verify-install coverage bench sbom complexity pages licences

export PYTHONDONTWRITEBYTECODE := 1
export PYTHONPYCACHEPREFIX := /tmp/beonux-ai-pycache
DESTDIR ?=
PREFIX ?= /usr
BASE = $(DESTDIR)$(PREFIX)
# The shell reads its plugins, and systemd the services of a person, only here.
PLUGINS := $(DESTDIR)/usr/lib/beonux-shell/PLUGINS

check:
	@python3 scripts/check-diagrams.py
	@python3 scripts/check-readme.py
	@python3 scripts/check-name.py
	@python3 scripts/check_names.py
	@python3 -I scripts/check_links.py
	@python3 -I scripts/check_versions.py
	@python3 -m py_compile usr/bin/beonux-assist usr/bin/beonux-agent usr/lib/tunnelward/ask usr/lib/beonux-ai/beonux_agent/*.py scripts/*.py fuzz/*.py
	@python3 -I scripts/check_inventory.py
	@python3 scripts/pages.py check
	@bash -n scripts/bench.sh scripts/release.sh scripts/try_package.sh pkg/arch/PKGBUILD
	@python3 -m json.tool shell/PLUGINS/BeonuxAI/plugin.json >/dev/null
	@python3 -m json.tool shell/PLUGINS/BeonuxAI/translations/fr.json >/dev/null
	@echo "[check] beonux-ai checks passed."

test: check
	@python3 -m unittest discover -s tests -v
	@$(MAKE) verify-install

# For whoever makes a package: the tests of both programs, which need only Python, and the installation.
test-package:
	@python3 -m unittest discover -s tests -p 'test_a*.py'
	@python3 -m unittest discover -s tests -p test_parts.py
	@$(MAKE) verify-install

install:
	@install -d "$(BASE)/bin" "$(BASE)/lib/beonux-ai/beonux_agent" "$(DESTDIR)/usr/lib/systemd/user" \
		"$(BASE)/share/applications" "$(BASE)/share/beonux/ai" "$(PLUGINS)/BeonuxAI/translations" \
		"$(BASE)/share/man/man1" "$(BASE)/share/licenses/beonux-ai" "$(BASE)/share/bash-completion/completions" \
		"$(BASE)/share/fish/vendor_completions.d" "$(BASE)/share/zsh/site-functions" "$(DESTDIR)/usr/lib/tunnelward"
	@install -m0755 usr/bin/beonux-assist usr/bin/beonux-agent "$(BASE)/bin/"
	@install -m0755 usr/lib/tunnelward/ask "$(DESTDIR)/usr/lib/tunnelward/"
	@install -m0644 usr/lib/beonux-ai/beonux_agent/*.py "$(BASE)/lib/beonux-ai/beonux_agent/"
	@install -m0644 usr/lib/systemd/user/beonux-ai.service "$(DESTDIR)/usr/lib/systemd/user/"
	@install -m0644 usr/share/applications/beonux-ai-setup.desktop "$(BASE)/share/applications/"
	@install -m0644 usr/share/beonux/ai/help.json "$(BASE)/share/beonux/ai/"
	@install -m0644 shell/PLUGINS/BeonuxAI/*.* "$(PLUGINS)/BeonuxAI/"
	@install -m0644 shell/PLUGINS/BeonuxAI/translations/*.json "$(PLUGINS)/BeonuxAI/translations/"
	@install -m0644 man/beonux-assist.1 man/beonux-agent.1 "$(BASE)/share/man/man1/"
	@install -m0644 LICENSE LICENSES/MIT.txt LICENSES/Apache-2.0.txt "$(BASE)/share/licenses/beonux-ai/"
	@for name in beonux-assist beonux-agent; do \
		install -m0644 "completions/$$name.bash" "$(BASE)/share/bash-completion/completions/$$name" && \
		install -m0644 "completions/$$name.fish" "$(BASE)/share/fish/vendor_completions.d/" && \
		install -m0644 "completions/_$$name" "$(BASE)/share/zsh/site-functions/" || exit 1; \
	done

# Each file that `install` wrote, by its name. No folder, and no choice of a person.
uninstall:
	@python3 scripts/uninstall.py "$(or $(DESTDIR),/)" "$(PREFIX)"

verify-install:
	@$(MAKE) --no-print-directory verify-prefix PREFIX=/usr
	@$(MAKE) --no-print-directory verify-prefix PREFIX=/usr/local

verify-prefix:
	@stage="$$(mktemp -d)" && trap 'rm -rf "$$stage"' EXIT && \
		$(MAKE) --no-print-directory install DESTDIR="$$stage" && \
		python3 -I scripts/check_install.py "$$stage" "$(PREFIX)"

.PHONY: verify-prefix

coverage:
	@python3 scripts/coverage.py

bench:
	@bash scripts/bench.sh

sbom:
	@python3 scripts/sbom.py --verify

# The manual pages and the words for Tab, from the command lines of the two programs.
pages:
	@python3 scripts/pages.py write

# Every file names its licence.
licences:
	@reuse lint --quiet

# It needs rust-code-analysis-cli 0.0.25.
complexity:
	@python3 -I scripts/complexity_check.py
