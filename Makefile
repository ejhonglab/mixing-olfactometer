# make              set up the toolchain if needed, then build everything into out/
#                   (parts to print in out/stl, plates for the laser cutter in out/laser)
#                   (only if params.toml, the code or ARGS changed since the last build)
# make ARGS="--set lever.handle_radius=70 --no-previews"
# make docs         build if needed and copy the pictures into docs/ (for the README)
# make sketch       draw the sketches of vials with septa and of the stage (septum_vials.md,
#                   septum_stage.md) into out/ and docs/; not part of a build, as it takes
#                   about 15 minutes
# make test         run the test suite
# make clean        delete the generated files (the next make builds from scratch)

PY   := venv/bin/python
ARGS ?=

.PHONY: all build docs sketch setup test clean

all: build

setup: venv/.ready

venv/.ready: requirements.txt setup.sh
	./setup.sh
	touch $@

# cad_build runs dock.build only if the contents of these inputs, or ARGS,
# changed since the last build that succeeded (it fails if any check fails)
build: venv/.ready
	@$(PY) -m cad_build dock.build --inputs params.toml requirements.txt dock -- $(ARGS)

ifneq ($(filter docs,$(MAKECMDGOALS)),)
ifneq ($(filter --no-previews,$(ARGS)),)
$(error make docs copies the pictures, so ARGS cannot include --no-previews)
endif
endif

docs: build
	cp out/*.png docs/

sketch: venv/.ready
	$(PY) -m dock.septum_pictures --out out
	cp out/septum_*.png out/septum_*.gif docs/

test: setup
	$(PY) -m pytest

clean:
	rm -rf out
