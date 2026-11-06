PYTHON ?= python3
BUILD ?= build
MAME ?= mame
# The user's copy of the arcade set (never committed). `make set SRC=...` rebuilds it here.
SET := arcade/robocop.zip
SRC ?= $(SET)

FRAMES ?= 600
# Headless MAME: SDL's dummy drivers and no input providers keep it off the macOS desktop (without
# them a run showed up on the user's screen and never exited); every run has an emulated-time cap.
MAMEENV := SDL_VIDEO_DRIVER=dummy SDL_AUDIO_DRIVER=dummy
MAMEHEADLESS := -noreadconfig -video none -sound none -keyboardprovider none -mouseprovider none \
	-joystickprovider none -uifontprovider none -skip_gameinfo
MAXSECONDS ?= 120

.PHONY: set verify info snap test clean

# Rebuilds the set in MAME 0.289's layout (old dumps carry the two PROMs at double size).
set:
	$(PYTHON) -I tools/fixset.py "$(SRC)" "$(SET)"

# Checks every ROM of the set against MAME's database (CRC-32 and SHA-1).
verify:
	$(MAME) -noreadconfig -rompath arcade -verifyroms robocop

# MAME's description of the board: CPUs, sound chips, screen, ROM regions.
info:
	@mkdir -p $(BUILD)/mame
	$(MAME) -noreadconfig -listxml robocop > $(BUILD)/mame/robocop.xml

# Headless snapshots of the original at the given frames (build/mame/snap/robocop/*.png).
snap:
	@mkdir -p $(BUILD)/mame
	cd $(BUILD)/mame && $(MAMEENV) MAMESNAP_FRAMES="$(FRAMES)" $(MAME) $(MAMEHEADLESS) \
		-rompath "$(CURDIR)/arcade" -nothrottle -seconds_to_run $(MAXSECONDS) \
		-autoboot_script "$(CURDIR)/tools/mamesnap.lua" robocop

test:
	$(PYTHON) -I -m unittest discover -s tests -v

clean:
	rm -rf $(BUILD)
