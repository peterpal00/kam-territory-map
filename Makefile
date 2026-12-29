# Developer commands. End users do not need any of this: they download the
# ready-made program from the GitHub Releases page (see README).
#
#   make install       install everything into .venv (needs uv)
#   make run           start the app
#   make test          unit + integration tests
#   make lint          ruff
#   make build         build the program for THIS computer into dist/
#                      (Windows: dist/KAM-Territory-Map-Windows.exe,
#                       macOS:   dist/KAM-Territory-Map-macOS-<arch>.zip)
#   make screenshots   refresh the README screenshots (app in English and Hungarian, finished maps)
#   make docs-images   everything in docs/images: screenshots, installation drawings, app icon
#   make geodata       rebuild the bundled map data from OpenStreetMap + KSH

UV ?= uv
APP := KAM Territory Map

ifeq ($(OS),Windows_NT)
  PLATFORM := Windows
else
  UNAME := $(shell uname -s)
  ifeq ($(UNAME),Darwin)
    PLATFORM := macOS
    ARCH := $(shell uname -m)
    ifeq ($(ARCH),arm64)
      MAC_LABEL := AppleSilicon
    else
      MAC_LABEL := Intel
    endif
  else
    PLATFORM := Linux
  endif
endif

.PHONY: install run test lint build screenshots docs-images install-pictures geodata example icon clean

install:
	$(UV) sync --all-groups

run:
	$(UV) run kam-territory-map

test:
	$(UV) run pytest

lint:
	$(UV) run ruff check src tests tools

example:
	$(UV) run python tools/make_example.py

icon:
	$(UV) run python tools/make_icon.py

screenshots:
	QT_QPA_PLATFORM=offscreen $(UV) run python tools/make_screenshots.py en
	QT_QPA_PLATFORM=offscreen $(UV) run python tools/make_screenshots.py hu

install-pictures:
	$(UV) run python tools/make_install_pictures.py

# The finished maps in docs/images (en_result_*.png) are also the reference pictures of the
# end-to-end test, so run this whenever the look of the maps changes on purpose.
docs-images: icon install-pictures screenshots

geodata:
	$(UV) run --group geo python tools/build_geodata.py

build:
	$(UV) sync --group build
	$(UV) run --group build pyinstaller --noconfirm --clean --distpath dist --workpath build packaging/kam_map.spec
ifeq ($(PLATFORM),Windows)
	powershell -NoProfile -Command "Move-Item -Force 'dist/$(APP).exe' 'dist/KAM-Territory-Map-Windows.exe'"
else ifeq ($(PLATFORM),macOS)
	cd dist && rm -f KAM-Territory-Map-macOS-$(MAC_LABEL).zip && \
		ditto -c -k --sequesterRsrc --keepParent "$(APP).app" KAM-Territory-Map-macOS-$(MAC_LABEL).zip
else
	@echo "Linux build is in dist/$(APP)/ (not published)"
endif

clean:
	rm -rf build dist .pytest_cache .ruff_cache
