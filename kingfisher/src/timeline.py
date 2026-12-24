"""Shared clock for picture and sound. Source frames are 1-based (as extracted); output is 24 fps."""
FPS = 24
FREEZE_SRC = 90      # wings fully open
FREEZE_LEN = 50      # extra frames held
CUT_SRC = 121        # the take's one hard cut: take-off -> tracking shot
SLOW_SRC, SLOW = 264, 3.0   # the settled perch at the end is slowed for the title
LAST_SRC = 288

def out_of(src):
    """Source frame -> output frame."""
    if src <= FREEZE_SRC:
        return src - 1
    o = min(src, SLOW_SRC) - 1 + FREEZE_LEN
    return o + max(0, src - SLOW_SRC) * SLOW

NOUT = int(out_of(LAST_SRC)) + 1
F0 = FREEZE_SRC - 1            # freeze starts (output frame)
F1 = F0 + FREEZE_LEN           # freeze releases

def src_of(o):
    """Output frame -> (fractional) source frame."""
    if o <= F0:
        return o + 1
    if o <= F1:
        return FREEZE_SRC
    s = o - FREEZE_LEN + 1
    return s if s <= SLOW_SRC else min(LAST_SRC, SLOW_SRC + (s - SLOW_SRC) / SLOW)

TOUCH_SRC = 244
CUT, TOUCH = int(out_of(CUT_SRC)), int(out_of(TOUCH_SRC))
WAIT_IN, WAIT_OUT = 6, 70
FLY_IN, FLY_OUT = CUT + 3, CUT + 54
SPEED_IN, SPEED_OUT = CUT + 62, CUT + 106
LAND_IN, LAND_OUT = TOUCH, TOUCH + 26
NAME_IN = TOUCH + 37
