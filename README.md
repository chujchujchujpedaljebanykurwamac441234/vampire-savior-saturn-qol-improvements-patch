⚠️ Note: This patch is 100% vibecoded ⚠️

# Vampire Savior - QOL improvements patch

A quality-of-life patch for **Vampire Savior (Japan)** on the **Sega Saturn**
(T-1229G, V1.000). It makes button mapping fully flexible, including L and R,
and removes menu friction for long versus sessions. Tested on a real Saturn
and in the Ymir emulator.

Current version: **v15**

## Changes

### Button config (OPTION MODE and pause menu)
- BUTTON CONFIG has 9 rows: LP, MP, HP, LK, MK, HK, DARK FORCE 1, DARK FORCE 2,
  FRIENDSHIP. (This change was the reason to make this patch. The original system did not allow to assign any actions to L and R buttons, other than Dark Force and Taunt. It made this port unplayable in case of controlers other than the original saturn ones being used, such as contemporary hitboxes with Xbox/Playstation button layout. One can now use all buttons for all actions, with obvious exception of Start button. Btw, I have no idea why there are two separate inputs for Dark Force activation. One is a macro for MP+MK, the other is for HP+HK combination. Both activate Dark Mode. Maybe its useful for some niche negative edge inputs?)
- To assign a row, put the cursor on it and press any of X, Y, Z, A, B, C, **L
  or R**. If another row already uses that button, the two rows swap.
- To clear a row, hold **RIGHT** for about 1 second. (This behavior is based on how contemporary fighters clear bindings)
- The same screen is used in the pause menu.
- Existing save data keeps working: the factory default layout means the same
  thing in the new format.

### Character select
- The NORMAL / TURBO / AUTO prompt after picking a character is gone. Game
  speed is set once in OPTION MODE → SPEED. (This change was made due to my habit of mashing buttons on character select, resulting in accidental selection of Normal mode, which no one plays)
- The colour is chosen by the **attack** assigned to the button you press, as
  on the arcade machine. L and R pick colours too when they hold attacks. (This change was made to make it easier to play for people used to playing Vampire Savior on Fightcade)
- The secret character codes that used L now use **START**. (I checked this on Shadow, but I don't know if it works on other characters. Let me know if you find any issues here)

### VERSUS
- The handicap question is skipped (the default handicap is used) and the
  handicap stars are hidden. (No one uses handicap, and risk of accidentally changing it on character select made it obvious to me that this feature has to be removed)
- Stage select: **START** starts and stops the random roulette. Any attack
  button, including L and R, stops it at once and picks the stage. (This change has been done to make the random stage select quicker than it was originally)
- On the result screen, **CONTINUE** is the first option and always the
  default. SELECT is second. (This change was made to make it easier to start a new round during prolonged play sessions)

### OPTION MODE
- TURBO SPEED is renamed **SPEED**, with the values NORMAL, TURBO, TURBO+1,
  TURBO+2 and TURBO+3. NORMAL is a new level with no turbo. TURBO is the
  default and matches the original turbo speed. TURBO+3 is now faster than
  TURBO+2. (No one is using other speeds than TURBO anyway, but I thought names like that are more transparent than star icons)
- The name of an option (SPEED, DAMAGE GAUGE) changes colour when its value
  differs from the factory default. (This change makes it easier to see whether any setting was changed by accident)
- A save that had a non-default TURBO SPEED shows one step lower after
  patching. Set it once again.

## How to apply

You need your own copy of the game as a Redump-style BIN/CUE. Only
**Track 01** changes. The audio tracks and the .cue file stay as they are.

The original Track 01 must match:

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| `Vampire Savior (Japan) (Track 01).bin` | 234393264 | `5B3BE220` | `3fe84905f90abe7c079f0376b6dab73e` | `02cab915f4036051a5575db178f194d5dfb7b509` |

1. Make a copy of the whole game folder. Keep the original untouched.
2. Apply `patch/Vampire Savior (Japan) (Track 01) - QOL v15.bps` to
   `Vampire Savior (Japan) (Track 01).bin` in the copy, using one of:
   - [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) (in a browser),
   - [Floating IPS (Flips)](https://github.com/Alcaro/Flips),
   - the script in this repository (Python 3, no extra packages):
     `python tools/bps.py apply "<original Track 01.bin>" "<patch.bps>" "<output Track 01.bin>"`
3. Save the result under the original file name `Vampire Savior (Japan) (Track 01).bin`
   so the .cue still finds it. Load the .cue in an emulator, or put the
   folder on an ODE or burn it to a CD-R.

The patched Track 01 should be: CRC32 `05C0E0DC`, MD5
`4e832d9268c80c233b52e44ef7c8e8e1`, SHA-1
`972874428c0caf273911aa83d64a7806c654b0d7`.

BPS checks the CRC32 of the input, so a wrong or modified track is refused
instead of being patched incorrectly.

## Bugs and feedback

Please open an [issue](../../issues) if something does not work as described.
Say whether you played on real hardware (which ODE or CD-R) or in an
emulator (which one and which version), and what you did right before the
problem.

## Source

- `src/make_patch_vN.py`: the patch builder for each version. Each one
  contains everything up to that version, and its docstring lists the changed
  addresses. Rebuild the release with
  `python src/make_patch_v15.py "<original Track 01.bin>" "<output Track 01.bin>"`.
  The output is byte-identical to the released patch.
- `tools/`: helpers used during development: ISO9660 listing and extraction,
  an SH-2 disassembler (`shdis.py`, needs `pip install capstone`), an SH-2
  assembler and simulator, cross-reference search, and the BPS tool.

No game data is included in this repository.

## Disclaimer

This is an unofficial fan patch. It is not affiliated with or endorsed by
Capcom or Sega. Vampire Savior is a trademark of Capcom.
