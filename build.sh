#!/bin/sh
# Build the DX4 launcher package and the example program.
# Usage: ./build.sh <path to 58-575203-200-317.kpa>
# Output: build/58-575203-200-999.kpa (copy to VTE_DATA/LL/APPS on the watch) and build/HELLO.BIN (copy to the root).
set -e
cd "$(dirname "$0")"
HOST="$1"
[ -f "$HOST" ] || { echo "usage: $0 <path to 58-575203-200-317.kpa>"; exit 1; }
PY="${PYTHON:-python3}"
CC="${CROSS:-arm-none-eabi-}gcc"
OBJCOPY="${CROSS:-arm-none-eabi-}objcopy"
OBJDUMP="${CROSS:-arm-none-eabi-}objdump"
CFLAGS="-mcpu=arm920t -marm -Os -ffreestanding -nostdlib -nostartfiles -fno-tree-loop-distribute-patterns -Wno-array-bounds"
mkdir -p build

"$CC" $CFLAGS -T src/app.ld -Wl,--no-warn-rwx-segments -o build/launcher.elf src/launcher.c -lgcc
"$OBJCOPY" -O binary -R .bss build/launcher.elf build/launcher.bin
"$CC" $CFLAGS -T examples/hello/prog.ld -Wl,--no-warn-rwx-segments -o build/hello.elf examples/hello/hello.c -lgcc
"$OBJCOPY" -O binary -R .bss build/hello.elf build/HELLO.BIN
for e in build/launcher.elf build/hello.elf; do
    [ "$("$OBJDUMP" -d "$e" | grep -c blx || true)" = 0 ] || { echo "$e contains BLX (not ARMv4T)"; exit 1; }
done

APP_ID="$("$PY" - "$HOST" <<'PYEOF'
import struct, sys
d = open(sys.argv[1], 'rb').read()
host_id = d[0x600 + 0x21c:0x600 + 0x21c + 17].decode('ascii')
print(host_id[:14] + '999')
PYEOF
)"
"$PY" tools/launcher_icon.py build/launcher_icon.png
"$PY" tools/mkkpa.py "$HOST" "build/$APP_ID.kpa" build/launcher.bin "$APP_ID" Launcher build/launcher_icon.png
echo "done: build/$APP_ID.kpa, build/HELLO.BIN"
