"""Shared clock for picture and sound. Source frames are 1-based (as extracted); output is 24 fps."""
FPS = 24
A_SRC, A_END = 14, 71            # ball drops, front on
B_SRC, B_END = 72, 117           # side-on volley; the take idles after the ball has left frame, so it is trimmed
FREEZE_SRC, FREEZE_LEN = 98, 54  # boot through the ball
C_SRC, C_END = 146, 240          # flight and net
NET_SRC, PHONE_SRC = 207, 222

CUTB = A_END - A_SRC + 1
F0 = CUTB + FREEZE_SRC - B_SRC   # freeze starts (output frame)
F1 = F0 + FREEZE_LEN             # freeze releases
CUTC = F1 + B_END - FREEZE_SRC + 1
NET = CUTC + NET_SRC - C_SRC
PHONE = CUTC + PHONE_SRC - C_SRC
SWIPE = PHONE + 40               # sport picker slides to Football
TAP = SWIPE + 28
PHONE_OUT = PHONE + 92
END = PHONE_OUT + 2
NOUT = END + 90
WHO_IN, WHO_OUT = 3, 43
GAME_IN, GAME_OUT = F0 + 6, F1 - 9
KICK = F0 - 3                    # the take's own contact sound
TOUCH = 50 - A_SRC               # first touch off the thigh

def src_of(o):
    if o < CUTB: return A_SRC + o
    if o <= F0: return B_SRC + o - CUTB
    if o <= F1: return FREEZE_SRC
    if o < CUTC: return FREEZE_SRC + o - F1
    return min(C_END, C_SRC + o - CUTC)
if __name__ == "__main__":
    print({k: v for k, v in globals().items() if k.isupper()}, NOUT / FPS)
