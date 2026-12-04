/* DX4 homebrew launcher v0.1 (runs at 0x2e0000 as the code of a host app). Lists A:\*.BIN, draws the names with a built-in
 * 5x7 font, and on a touch loads the chosen file into pool [9] and jumps to it.
 * A .BIN starts with the app header {load, entry, init_size, total_size}; load must be PROG_POOL.
 * Directory API: findfirst 0x7ec(pattern, blk, attr) / findnext 0x7f0(blk),
 * 0 = found; the name is at blk+0xe. chdir = 0x7dc. Button or system event: back to the watch menu. ARMv4T build. */
typedef unsigned int u32;
#define SLOT(off) (*(void **)(0x358 + (off)))

struct bg { short w, h; unsigned char fmt; int buf; };
struct rect { short x, y, w, h; };
struct zone { unsigned char type, pad; short x, y, w, h, min_ms, max_ms, unused; int threshold; u32 event; };

typedef void (*fn_i)(int);
typedef int (*fn_ret_i)(int);
typedef int (*fn_v)(void);
typedef int (*fn_ii)(int, int);
typedef int (*fn_open_bg)(int, struct bg *);
typedef void (*fn_fill)(int, struct rect *, short);
typedef u32 (*fn_event)(void);
typedef void (*fn_zones)(struct zone *, int);
typedef int (*fn_open)(const char *, int);
typedef int (*fn_read)(int, void *, int);
typedef int (*fn_seek)(int, int, int);
typedef int (*fn_find)(const char *, void *, int);
typedef int (*fn_next)(void *);
typedef int (*fn_entry)(int);
typedef int (*fn_memmap)(const u32 *);
typedef u32 (*fn_pool)(int);

enum { W = 240, H = 280, ROW = 40, ROWS = H / ROW, NAME = 13, SCALE = 3 };
enum { PROG_POOL = 0x3c1100, PROG_POOL_SIZE = 0xc0000 };        /* = examples/hello/prog.ld */
enum { EV_EXIT = 0xf0a10000 };
static const u32 memmap[18] = { 0x400, 0x69000, 0, 0, 0, 0, 0x20d00, 0, 0, PROG_POOL_SIZE, 0, 0, 0, 0, 0, 0, 0, 0 };
static struct zone zones[1] = { { 0, 0, 0, 0, W, H, 0, 2000, 0, 1, 0x33000000 } };

/* 5x7 glyphs, one byte per column, bit 0 = top row. Unknown characters draw as '?'. */
static const char chars[] = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ.-_~?";
static const unsigned char font[][5] = {
    {0x3E,0x51,0x49,0x45,0x3E},{0x00,0x42,0x7F,0x40,0x00},{0x42,0x61,0x51,0x49,0x46},{0x21,0x41,0x45,0x4B,0x31},
    {0x18,0x14,0x12,0x7F,0x10},{0x27,0x45,0x45,0x45,0x39},{0x3C,0x4A,0x49,0x49,0x30},{0x01,0x71,0x09,0x05,0x03},
    {0x36,0x49,0x49,0x49,0x36},{0x06,0x49,0x49,0x29,0x1E},
    {0x7E,0x11,0x11,0x11,0x7E},{0x7F,0x49,0x49,0x49,0x36},{0x3E,0x41,0x41,0x41,0x22},{0x7F,0x41,0x41,0x22,0x1C},
    {0x7F,0x49,0x49,0x49,0x41},{0x7F,0x09,0x09,0x01,0x01},{0x3E,0x41,0x41,0x51,0x32},{0x7F,0x08,0x08,0x08,0x7F},
    {0x00,0x41,0x7F,0x41,0x00},{0x20,0x40,0x41,0x3F,0x01},{0x7F,0x08,0x14,0x22,0x41},{0x7F,0x40,0x40,0x40,0x40},
    {0x7F,0x02,0x04,0x02,0x7F},{0x7F,0x04,0x08,0x10,0x7F},{0x3E,0x41,0x41,0x41,0x3E},{0x7F,0x09,0x09,0x09,0x06},
    {0x3E,0x41,0x51,0x21,0x5E},{0x7F,0x09,0x19,0x29,0x46},{0x46,0x49,0x49,0x49,0x31},{0x01,0x01,0x7F,0x01,0x01},
    {0x3F,0x40,0x40,0x40,0x3F},{0x1F,0x20,0x40,0x20,0x1F},{0x7F,0x20,0x18,0x20,0x7F},{0x63,0x14,0x08,0x14,0x63},
    {0x03,0x04,0x78,0x04,0x03},{0x61,0x51,0x49,0x45,0x43},
    {0x00,0x60,0x60,0x00,0x00},{0x08,0x08,0x08,0x08,0x08},{0x40,0x40,0x40,0x40,0x40},{0x08,0x04,0x08,0x10,0x08},
    {0x02,0x01,0x51,0x09,0x06},
};

static char names[ROWS][NAME];
static int count;
static u32 blk[0x80];                                    /* find block, 0x11c bytes used by the firmware */

static void fill(int x, int y, int w, int h, short colour)
{
    struct rect r = { (short)x, (short)y, (short)w, (short)h };
    ((fn_fill)SLOT(0x1bc))(0, &r, colour);               /* FillTextBlock on layer 0 */
}

static void text(int x, int y, const char *s, short colour)
{
    for (; *s; s++, x += 6 * SCALE) {
        char c = *s >= 'a' && *s <= 'z' ? *s - 32 : *s;
        int g = 0;
        while (chars[g] && chars[g] != c) g++;
        if (!chars[g]) g--;                              /* '?' */
        for (int col = 0; col < 5; col++)
            for (int row = 0; row < 7; row++)
                if (font[g][col] >> row & 1)
                    fill(x + col * SCALE, y + row * SCALE, SCALE, SCALE, colour);
    }
}

static void draw(int selected, short colour)
{
    fill(0, selected * ROW, W, ROW, colour);
    text(6, selected * ROW + (ROW - 7 * SCALE) / 2, names[selected], 0x7fff);
}

/* Load A:\<name> into the program pool; returns its entry, or 0 if the file is not a valid program. */
static u32 load(const char *name)
{
    char path[3 + NAME] = "A:\\";
    for (int i = 0; (path[3 + i] = name[i]); i++) {}
    u32 h[4];
    int fd = ((fn_open)SLOT(0x7b8))(path, 0);
    if (fd < 0)
        return 0;
    int ok = ((fn_read)SLOT(0x7c0))(fd, h, 16) == 16 && h[0] == PROG_POOL && h[1] > h[0] && h[1] < h[0] + h[2]
          && h[2] >= 16 && h[3] >= h[2] && h[3] <= PROG_POOL_SIZE;
    if (ok) {
        ((fn_seek)SLOT(0x7c8))(fd, 0, 0);
        ok = ((fn_read)SLOT(0x7c0))(fd, (void *)h[0], h[2]) == (int)h[2];
    }
    ((fn_i)SLOT(0x7bc))(fd);
    if (!ok)
        return 0;
    for (volatile char *p = (char *)(h[0] + h[2]); p < (char *)(h[0] + h[3]); p++)
        *p = 0;                                          /* bss */
    return h[1];
}

int main(int arg)
{
    ((fn_ret_i)SLOT(0x65c))(0x30);                       /* SetSystemClock */
    ((fn_memmap)SLOT(0xe28))(memmap);
    if (((fn_pool)SLOT(0xe34))(7) != PROG_POOL || ((fn_pool)SLOT(0xe34))(4) != 0x3a0400)
        return EV_EXIT;                                  /* pool not where programs are linked */
    ((fn_i)SLOT(0x1c8))(1);                              /* NewScreen */
    struct bg b = { W, H, 4, ((fn_ret_i)SLOT(0xe34))(4) };
    ((fn_open_bg)SLOT(0x1ac))(0, &b);                    /* OpenBG layer 0 */
    ((fn_i)SLOT(0x1b4))(0);                              /* ClearBG (black) */
    ((fn_ii)SLOT(0x107c))(((fn_v)SLOT(0x3ac))(), 1);
    ((fn_zones)SLOT(0x1564))(zones, 1);                  /* full-screen touch zone */
    ((fn_i)SLOT(0x1528))(1);
    ((fn_v)SLOT(0x1580))();

    /* ponytail: one screen of ROWS names, no scrolling; add it when A: holds more programs than that */
    if (((fn_ret_i)SLOT(0x7dc))((int)"A:\\") == 0)      /* chdir, as the firmware does before findfirst */
        for (int r = ((fn_find)SLOT(0x7ec))("*.BIN", blk, 0x77); r == 0 && count < ROWS;
             r = ((fn_next)SLOT(0x7f0))(blk)) {
            const char *n = (const char *)blk + 0xe;
            for (int i = 0; i < NAME - 1 && (names[count][i] = n[i]); i++) {}
            count++;
        }
    for (int i = 0; i < count; i++)
        draw(i, i & 1 ? 0x0842 : 0x1084);                /* alternating dark greys */
    if (count == 0)
        text(6, (H - 7 * SCALE) / 2, "NO .BIN", 0x7c00);
    ((fn_v)SLOT(0x3f8))();

    for (;;) {
        ((fn_v)SLOT(0x1dc))();                           /* refresh */
        u32 ev = ((fn_event)SLOT(0x3f4))();
        if (ev == 0)
            continue;
        if (ev == EV_EXIT || ev == 0xf0a00002 || (ev & 0xf0000000) == 0x50000000)
            return ev;                                   /* button or system: back to the watch menu */
        if ((ev & 0xff000000) != 0x31000000)             /* finger down: 0x31000000 | y << 12 | x */
            continue;
        int i = ((ev >> 12) & 0xfff) / ROW;
        if (i >= count)
            continue;
        draw(i, 0x001f);                                 /* blue while loading */
        ((fn_v)SLOT(0x1dc))();
        u32 entry = load(names[i]);
        if (entry)
            return ((fn_entry)entry)(arg);               /* the program's exit code goes back to the system */
        draw(i, 0x7c00);                                 /* red: not a program for this launcher */
    }
}

/* Loader header: {load address, entry, bytes to copy, total bytes incl. zeroed bss}. Sizes come from app.ld. */
extern char _init_size[], _total_size[];
__attribute__((section(".header"), used))
const u32 header[4] = { 0x2e0000, (u32)main, (u32)_init_size, (u32)_total_size };
