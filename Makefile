# Castelian+ : reconstruire le patch, tester, fabriquer la documentation.
# La ROM d'origine (non fournie) : rom/castelian.nes, ou make ROM=chemin/vers/la.rom
ROM ?= rom/castelian.nes
PY  ?= python3
GENERATORS = cage escalier portes horde saut blocs puits finale

.PHONY: patch check towers test docs clean

patch:
	@mkdir -p build
	$(PY) src/castelian_towers.py build "$(ROM)" towers build/castelian_plus.nes --ips patch/castelian_plus.ips --titre PLUS

check:
	$(PY) src/castelian_towers.py check "$(ROM)" towers

towers:
	@for g in $(GENERATORS); do $(PY) src/$$g.py || exit 1; done

test:
	CASTELIAN_ROM="$(ROM)" $(PY) src/test_tours.py

docs:
	CASTELIAN_ROM="$(ROM)" $(PY) docs/src/captures.py
	$(PY) docs/src/plans.py
	$(PY) docs/src/build_pdfs.py docs

clean:
	rm -rf build docs/src/build src/__pycache__ docs/src/__pycache__
