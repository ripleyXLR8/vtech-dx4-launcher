/* Minimal program for the DX4 launcher: four coloured bands, then back to the watch menu on the button.
 * Built by build.sh into HELLO.BIN; copy it to the root of the watch disk and pick it in the launcher.
 * Rules for launcher programs: linked at 0x3c1100 (prog.ld), ARMv4T code (-mcpu=arm920t -marm, no BLX),
 * do NOT call the memory map slot 0xe28 (the launcher already did), return an exit event code. */
typedef unsigned int u32;
#define SLOT(off) (*(void **)(0x358 + (off)))            /* firmware jump table */

struct bg { short w, h; unsigned char fmt; int buf; };
struct rect { short x, y, w, h; };

typedef void (*fn_i)(int);
typedef int (*fn_ret_i)(int);
typedef int (*fn_v)(void);
typedef int (*fn_ii)(int, int);
typedef int (*fn_open_bg)(int, struct bg *);
typedef void (*fn_fill)(int, struct rect *, short);
typedef u32 (*fn_event)(void);

int main(int arg)
{
    (void)arg;
    ((fn_i)SLOT(0x1c8))(1);                              /* NewScreen */
    struct bg b = { 240, 280, 4, ((fn_ret_i)SLOT(0xe34))(4) };   /* layer buffer from the launcher's memory map */
    ((fn_open_bg)SLOT(0x1ac))(0, &b);                    /* OpenBG layer 0 */
    ((fn_i)SLOT(0x1b4))(0);                              /* ClearBG */
    ((fn_ii)SLOT(0x107c))(((fn_v)SLOT(0x3ac))(), 1);
    ((fn_i)SLOT(0x1528))(1);
    ((fn_v)SLOT(0x1580))();

    static const short colours[4] = { 0x7c00, 0x03e0, 0x001f, 0x7fff };   /* RGB555: red, green, blue, white */
    for (int i = 0; i < 4; i++) {
        struct rect r = { 0, (short)(i * 70), 240, 70 };
        ((fn_fill)SLOT(0x1bc))(0, &r, colours[i]);       /* FillTextBlock */
    }
    ((fn_v)SLOT(0x3f8))();

    for (;;) {
        ((fn_v)SLOT(0x1dc))();                           /* refresh */
        u32 ev = ((fn_event)SLOT(0x3f4))();              /* next event, 0 if none */
        if (ev == 0xf0a10000 || ev == 0xf0a00002)
            return ev;                                   /* the system asks the program to quit */
        if ((ev & 0xf0000000) == 0x50000000)
            return 0xf0a10000;                           /* the button: quit */
    }
}

/* Program header: {load address, entry, bytes to copy, total bytes incl. zeroed bss}. Sizes come from prog.ld. */
extern char _init_size[], _total_size[];
__attribute__((section(".header"), used))
const u32 header[4] = { 0x3c1100, (u32)main, (u32)_init_size, (u32)_total_size };
