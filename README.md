# DX4 Launcher v0.2

<img src="launcher_icon.png" width="96" align="right" alt="Launcher icon">

A homebrew program launcher for the VTech **KidiZoom Smartwatch DX4**.

The Launcher installs as an extra game **without replacing any app**. It lists the `.BIN` programs at the root
of the watch and runs the one you tap.

**Programs for the Launcher:**

- 🎮 **[Game Boy emulator](https://github.com/ripleyXLR8/vtech-dx4-gameboy)**: original Game Boy games at full
  speed, with sound and touch controls ([download](https://github.com/ripleyXLR8/vtech-dx4-gameboy/releases)).
- 🔫 **[Doom](https://github.com/ripleyXLR8/vtech-dx4-doom)**: the shareware episode with sound effects and OPL2
  music ([download](https://github.com/ripleyXLR8/vtech-dx4-doom/releases)).

> **Unofficial project**, not affiliated with VTech. It changes the contents of a device made for children:
> use it at your own risk. The Launcher writes nothing to the watch firmware, and uninstalling it means
> deleting one file.
> This repository contains **no VTech files**. You build the install package from your own copy of a free
> game, downloaded with the official software.

---

## Contents

1. [What you need](#1-what-you-need)
2. [Get the host game](#2-get-the-host-game)
3. [Build the Launcher](#3-build-the-launcher)
4. [Install it on the watch](#4-install-it-on-the-watch)
5. [Use the Launcher](#5-use-the-launcher)
6. [Add programs](#6-add-programs)
7. [Write your own programs](#7-write-your-own-programs)
8. [Uninstall](#8-uninstall)
9. [Troubleshooting](#9-troubleshooting)
10. [How it works](#10-how-it-works)
11. [Limitations of v0.2](#11-limitations-of-v02)

---

## 1. What you need

| | |
|---|---|
| Watch | KidiZoom Smartwatch DX4 (ref. 5752) and its USB cable |
| VTech software | the watch's official PC software, to download the host game |
| Compiler | [Arm GNU Toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads) `arm-none-eabi`, tested with 12.2 (Windows: `winget install Arm.ArmGnuToolchain`) |
| Python | Python 3 with [Pillow](https://pypi.org/project/pillow/) (`pip install pillow`) |
| Shell | any `sh`: Git Bash on Windows, Terminal on macOS or Linux |

## 2. Get the host game

To build the Launcher you need the **header** of the free game package **58-575203-200-317**. The game's name
depends on the language: *Ask Flora* (EN), *Devine pâquerette* (FR), *Ja oder Nein?* (DE)…

Only its first 0x600 bytes and its info block are reused. The header holds an encrypted block, a key and a
mask that cannot be made without VTech's key. Everything else (code, titles, icon) is built by
`tools/mkkpa.py`. None of the game's content ends up in the Launcher, which weighs **92 KB**.

1. Download this game to the watch with the VTech software.
2. The software keeps a copy on the PC. On Windows it is in:
   ```
   C:\ProgramData\VTech\DA\Kidizoom\<language_folder>\APPS\58-575203-200-317\58-575203-200-317.kpa
   ```
   (`<language_folder>` is for example `1705_FR_fre`.)

The real game stays installed and playable: the Launcher is a separate app with its own number (`-999`).

## 3. Build the Launcher

```sh
git clone https://github.com/ripleyXLR8/vtech-dx4-launcher.git
cd vtech-dx4-launcher
./build.sh "/c/ProgramData/VTech/DA/Kidizoom/1705_FR_fre/APPS/58-575203-200-317/58-575203-200-317.kpa"
```

Useful variables:
- `PYTHON=py` on Windows, if `python3` does not exist;
- `CROSS=/path/to/arm-none-eabi-` if the compiler is not in your `PATH`.

The script writes to `build/`:
- `58-575203-200-999.kpa`: the Launcher, ready to install;
- `HELLO.BIN`: an example program.

The script also checks that the code contains no `BLX` instruction, which the watch's CPU does not support.

## 4. Install it on the watch

1. Plug in the watch: it shows up as a USB drive.
2. Copy `build/58-575203-200-999.kpa` into the watch's `VTE_DATA\LL\APPS\` folder.
3. Copy `build/HELLO.BIN` to the **root** of the drive, next to the `DCIM`, `VTE_DATA`… folders.
4. Eject the watch properly, unplug it, then restart it.

The **Launcher** shows up among the games, with the rocket icon.

## 5. Use the Launcher

- The screen lists up to **7 programs**: every `*.BIN` file at the root of the watch, one per band.
- **Tap a name** to run the program. The band turns **blue** while it loads.
- A band that turns **red** means the file is not a valid program for the Launcher: missing header, wrong
  address or program too large. Nothing else happens.
- **NO .BIN** is shown when there is no program at the root.
- The watch's **button** goes back to the menu, from the Launcher and from most programs.
- When a program ends, the watch goes back to its own menu, not to the Launcher.

## 6. Add programs

Copy the `.BIN` file to the root of the watch. The watch sees that drive as `A:\`; on Windows it is often `D:\`.
To update a program, just copy its `.BIN` again; the Launcher does not need to change.

Names are shown in capitals, in 8.3 format: `NAME.BIN`, 8 characters at most.

## 7. Write your own programs

The complete example is in `examples/hello/`: `hello.c` and the linker script `prog.ld`.

### Rules

1. **Address**: the program is linked and loaded at `0x3C1100`. It must not exceed **0xC0000 bytes
   (768 KB)**, `.bss` included; `prog.ld` checks this.
2. **Header**: the first 16 bytes of the file are `{load address, entry point, bytes to copy, total size
   including bss}`. The Launcher rejects the file if `address ≠ 0x3C1100`.
3. **CPU**: ARM920T, so **ARMv4T**. Compile with `-mcpu=arm920t -marm`. A `BLX` instruction (ARMv5) crashes
   the watch and leaves the screen black.
4. **No C library** is provided: `-ffreestanding -nostdlib`. Add `-fno-tree-loop-distribute-patterns` so that
   GCC does not call `memset` or `memcpy` behind your back.
5. **Do not declare the memory map again** (call `0xE28`): the Launcher already did, and your code lives in
   one of its regions.
6. **Exit**: `main(int arg)` must **return** an exit event code, for example `0xF0A10000`.
7. **Stack**: the program runs on the system stack. For large local variables, set up your own stack.

### Calling the system

Every system function goes through a table of pointers at the fixed address `0x358`:

```c
#define SLOT(off) (*(void **)(0x358 + (off)))
((void (*)(int))SLOT(0x1c8))(1);   /* NewScreen(1) */
```

Known slots (reverse-engineered, use with care):

| Slot | Purpose |
|---|---|
| `0x1c8` | NewScreen(1) |
| `0xe34` | `n` → address of a memory region; `0xe34(4)` = 240×280×2 screen buffer |
| `0x1ac` | OpenBG(layer, &{w, h, fmt=4, buffer}) |
| `0x1b4` | ClearBG(layer) |
| `0x1bc` | FillTextBlock(layer, &{x, y, w, h}, colour): fills a rectangle |
| `0x107c`, `0x3ac`, `0x1528`, `0x1580`, `0x3f8` | display start-up sequence (see `hello.c`) |
| `0x1dc` | refresh the screen |
| `0x3f4` | read the next event (0 = none) |
| `0x1564` | register touch zones (table, count) |
| `0x65c` | SetSystemClock(MHz): `0x0C`, `0x24`, `0x30`, `0x54`, `0x60` |
| `0x670` | time counter, **counting down**, about 1 tick/ms |
| `0xe04` / `0xe10` | system malloc / free |
| `0x7b8` | open(path, mode): `0` = read, `0x402` = create/write; paths like `A:\...` |
| `0x7bc` / `0x7c0` / `0x7c4` / `0x7c8` | close / read / write / seek(fd, pos, 0) |
| `0x7cc` | delete a file |
| `0x7dc` | change directory |
| `0x7ec` / `0x7f0` | findfirst(pattern, block, 0x77) / findnext(block): 0 = found, name at block+0xE (0x11C-byte block) |
| `0x7c` | system beep (id, e.g. `0x800C`) |

### Screen

- 240×280 pixels, 16-bit **RGB555** colours: `0x7C00` red, `0x03E0` green, `0x001F` blue, `0x7FFF` white.
  Bit 15 makes the pixel transparent.
- Once `OpenBG` is done, you can also write pixels straight into the layer buffer:
  `u16 *fb = (u16 *)0xe34(4)`, then `fb[y * 240 + x]`, and call `0x1dc` to refresh.

### Events

| Code | Meaning |
|---|---|
| `0xF0A10000`, `0xF0A00002` | the system asks the program to quit |
| `0x5xxxxxxx` | physical button (`0x5000010E`): quit on these codes too |
| `0x31000000 \| y<<12 \| x` | finger down |
| `0x33000000 \| y<<12 \| x` | finger moved (drag zone) |
| `0x30000000 \| y<<12 \| x` | finger up |

To receive touch events, register a 0x18-byte zone
`{u8 type, pad; s16 x, y, w, h, min_delay, max_delay, unused; s32 threshold; u32 event}`. Type 0 (drag)
sends the codes above. Example, one full-screen zone:
`{0, 0, 0, 0, 240, 280, 0, 2000, 0, 1, 0x33000000}` passed to `0x1564(zones, 1)`.

### Files

The watch sees its drive as `A:`. `C:` cannot be opened while a program runs. Writing a log to `A:\MYLOG.TXT`
is the easiest way to debug: read it back on the PC afterwards.

## 8. Uninstall

Delete `VTE_DATA\LL\APPS\58-575203-200-999.kpa` from the watch, and the `.BIN` files at the root if you wish.

## 9. Troubleshooting

| Symptom | Likely cause |
|---|---|
| The Launcher does not show up | file in the wrong place (it must be in `VTE_DATA\LL\APPS\`), the watch's language is missing from the host game (the -317 has EN/FR/ES/NL/IT/DE), or the watch was not restarted |
| It shows up under another name or category | wrong host file: make sure you use the **-317** |
| Red band | the `.BIN` is not linked at `0x3C1100` or is larger than 768 KB |
| Black screen, frozen watch | the program crashed (`BLX`, stack, overwritten memory…). Use the **switch on the back of the watch** to restart it: nothing is damaged |
| The Launcher disappears after a sync | how the VTech software reacts to number -999 is not known yet: copy the file again |

## 10. How it works

- A `.kpa` app holds a `VTKiDi` header, a clear info block at `0x600` (section tables, `GAME` category, app
  number, languages), then a payload at `0xA00`. The payload is scrambled per 512-byte sector:
  `plain_word = word ^ mask[i] ^ sector_number`.
- Each app has its own mask. `tools/kpa_tool.py` recovers it from the padding sectors.
- Section `0x8000` holds the ARM code, copied to `0x2E0000` and run. The watch does not check its contents:
  the loader only checks that the file is larger than 255 bytes.
- To build its list of apps, the watch checks the package layout and the language, but **neither the file
  name nor the app number**.
- So `tools/mkkpa.py` builds a minimal package. It reuses the -317's header and info block, sets the number to
  `-999`, and rewrites the section tables:
  - `0x8000`: the code;
  - `0x8012` to `0x8018`: the menu titles, one section per language;
  - `0x801B`: the icon, 64×64 and 128×128 (the latter stored as four 64×64 tiles), 4 bytes A, B, G, R per
    pixel.

  The menu reads nothing else, and the games' resource sections (`0x8001`, `0x8002`, `0x8008`…) are
  optional.
- `tools/launcher_icon.py` draws the pixel-art icon.
- The Launcher declares a memory map whose region 9 (768 KB at `0x3C1100`) receives the programs. It lists
  `A:\*.BIN` with the firmware's `findfirst`/`findnext`, loads the chosen file at its address, clears its
  `.bss` and jumps to it.

## 11. Limitations of v0.2

- 7 programs at most, no scrolling.
- When a program ends, the watch goes back to its own menu, not to the Launcher.
- Tested on a single watch, with the French catalogue. Whether a package built for one watch works on another
  is not known yet: see [issue #1](https://github.com/ripleyXLR8/vtech-dx4-launcher/issues/1).
- Programs tested with the Launcher: [Doom](https://github.com/ripleyXLR8/vtech-dx4-doom) and the
  [Game Boy emulator](https://github.com/ripleyXLR8/vtech-dx4-gameboy). The `HELLO.BIN` example follows the same
  rules.

## License

MIT: see [LICENSE](LICENSE). VTech and KidiZoom are trademarks of VTech Holdings; this project is neither
affiliated with nor endorsed by VTech.
