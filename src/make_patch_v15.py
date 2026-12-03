"""
Vampire Savior (Saturn, JP, T-1229G V1.000) - button config patch + no speed/auto prompt + no handicap prompt/stars + RESULT menu CONTINUE first, version 15.

BUTTON CONFIG gets 9 rows - LP, MP, HP, LK, MK, HK, DARK FORCE1, DARK FORCE2,
FRIENDSHIP - and every row is assigned by pressing a button: X, Y, Z, A, B,
C, L or R. Pressing a button that another row already uses swaps them.

Storage (same 8 bytes per player, 0x060A427A / 0x060A4282) is reinterpreted
as "physical button X,Y,Z,A,B,C,L,R -> action" (0..5 attacks, 6 DF1, 7 DF2,
8 FRIENDSHIP, 9 none). The original defaults 0,1,2,3,4,5,6,8 mean exactly
the same thing in the new format, so default saves keep working.

Changed code in V.BIN (loaded at 0x0600D000):
  0x06032CA2   mapping builder (button -> action table) + helper FIND
  0x0603274E.. menu input: 9 rows, assign-by-press incl. L/R, no L/R cycling
  0x06032A18   OPTION-screen draw loop, 0x06033112 pause-screen draw loop
  0x06032C3A / 0x060332A6 row y positions, 0x06032CD8 OPTION cursor table

Version 3 also removes the NORMAL/TURBO/AUTO prompt after character select:
  the first player to pick gets TURBO, the second gets NORMAL. The prompt
  type is player_struct[5]/2, dispatched through the table at 0x0606DA64:
    0 -> 0x0604C098  4-option menu (first picker)
    1 -> 0x0604C1AE  NORMAL/TURBO   (unchanged)
    2 -> 0x0604C2A0  NORMAL/AUTO    (second picker) -> redirected to type 3
    3 -> 0x0604C39A  no menu, NORMAL (original code path)
  Type 0 is replaced by a stub that sets cursor = 1 (TURBO) and jumps into
  the original confirm code at 0x0604C160 (cursor -> turbo/auto via 0x0606DA7C).

Version 4 also removes the VERSUS handicap question (state 3 of the pre-match
  screen, handler 0x0604B4F0). Each player's input block is replaced so that on
  the first frame it calls the original confirm effect 0x06041438(player),
  sets the handicap to 3 (4 stars, game default; P1 0x060A4302, P2 0x060A4303)
  and sets the confirmed flag (0x060A4306 bit 0/1). The post-confirm delay
  (0x0609404C, set at 0x0604B3EA) goes from 20 frames to 1. Stage select
  (state 4) is untouched.

Version 5 also hides the handicap stars (drawn every frame by 0x0604B41E
  during the handicap and stage-select phases): the two jsr calls that print
  the star rows (0x0604B458 P1, 0x0604B492 P2) become nop. Their stack
  arguments are still pushed and popped, so the stack stays balanced.
  PLAYER1/PLAYER2 labels are kept.

Version 6 swaps SELECT and CONTINUE on the VERSUS RESULT screen (cursor byte
  0x060A4314, menu handler 0x0604045E, confirm 0x0604058C): the left slot now
  shows CONTINUE (sprite ids at 0x060404DC / 0x060404E0 swapped), cursor 0
  means CONTINUE and 1 means SELECT (compares at 0x06040598 / 0x0604059E
  swapped). The mode init already resets the cursor to 0; the SELECT path also
  resets it to 0 (a redundant exts.w at 0x060405B6 becomes mov.b r4,@r3), so
  CONTINUE is always the default.

Version 7 moves SELECT 8 px right (x 0x9C -> 0xA4, word at 0x060404C6) and its
  cursor bat too (0x0606B19E: 0x84 -> 0x8C), so the bat no longer covers the
  end of the longer CONTINUE label (labels are left-anchored, bat = cursor+2..+22).

Version 8:
  Stage select (handler 0x0604B758): START (0x8000) toggles the roulette instead
  of R (0x0604B772); confirm mask 0x7700 -> 0x77C0 so L/R also pick (0x0604B838);
  hidden "L held" variant now needs L held but not newly pressed (0x0604B7AE);
  a confirm while spinning stops instantly on the current stage (0x0604B7E8,
  no deceleration state; table entry 0x0606D98C -> 0x0604B8E6).
  Character select: colour/confirm by ATTACK, not physical button. Helper ATKSEL
  at 0x0604B870 (old deceleration state) returns game-mapped new presses
  (pad +20) & 0x7700, ignoring DARK FORCE combos (0x4400/0x2200), T = none.
  Confirm test 0x0604BC6E and colour picker 0x0604BDC8 use it.

Version 9: character-select secret codes use START instead of physical L:
  tap counters 0x0604BFF4 / 0x0604C02C (constant 0x0604C0B6: 0x0080 -> 0x8000),
  held check in colour picker 0x0604BE44 (extu.w -> swap.b, then tst #128 = bit 15).

Version 10: BUTTON CONFIG - pressing the button that already holds the row's
  action clears it (button -> action 9 = none); otherwise assign/swap as before.

Version 11: OPTION MODE - TURBO SPEED stars and DAMAGE GAUGE number change
  colour when not at factory default (turbo 0x060940A9 default 0, damage
  0x060940AA default 1, from init 0x0600D224). Turbo: palette 9/10 -> 16/17 when
  changed (0x060324DE); damage: 16/17 -> 9/10 when changed (0x0603257C). The
  label's stack pop is folded into the following add (#8 -> #12).

Version 12 (replaces the v10/v11 behaviour):
  BUTTON CONFIG: holding RIGHT for 60 frames clears the cursor row's action from
  every button (button -> action 9 = none); pressing an assigned button again
  does nothing (as in v9). Hook: the dead "right" branch at 0x060327CC jumps to
  HOLD (after MASKS in the handler area); per-player hold counter at
  0x060C1884/85 (formerly the roulette deceleration, dead since v8).
  OPTION MODE: the LABEL of TURBO SPEED / DAMAGE GAUGE is drawn with palette
  38 (39 when the cursor is on it) instead of 12/13 when the value is not the
  factory default (turbo 0, damage 1); the values keep their original colours.
  Helper LBLCOL is also in the handler area.

Version 13: TURBO SPEED becomes SPEED with an extra 0-star level = normal speed
  (frame-skip pattern 0). Stored value 0x060940A9 is now 0..4 (0 = no stars,
  1..4 = old 0..3; factory default 1, init 0x0600D250). Option count table
  0x060681EF 4 -> 5; star strings via new 5-entry table STARS5 (pool 0x060325B8);
  speed lookup in character select (0x0604C186 / 0x0604C276) is now
  NEWSPD[(turbo&1)*5 + level] (pools 0x0604C1D4 / 0x0604C2D4); 0x060189BC
  path uses SPD2 = [00] + old table (pool 0x06018A5C). Label string at
  0x0605FAD8 -> "SPEED" (same right edge). LBLCOL default for SPEED -> 1.

Version 14: SPEED values shown as text NORMAL / TURBO / TURBO+1..+3 (STARS5 now
  points to new strings) in the text value palette 16/17 (0x060324E8/EA).

Version 15: TURBO+3 uses frame-skip pattern 10 (0x92449244, 10/32 extra
  frames) instead of 8 (same as TURBO+2). NEWSPD last byte 08 -> 0A.

Usage: python make_patch_v15.py <original Track 01.bin> <output Track 01.bin>
"""
import struct, sys, shutil

BASE = 0x0600D000
V_LBA, V_SIZE = 17857, 410704          # V.BIN on the data track

# ---------------------------------------------------------------- assembler
class Asm:
    def __init__(self, org):
        self.org = org; self.buf = bytearray(); self.labels = {}; self.fix = []
    @property
    def pc(self): return self.org + len(self.buf)
    def label(self, n): self.labels[n] = self.pc
    def w(self, v): self.buf += struct.pack('>H', v & 0xFFFF)
    def l(self, v): self.buf += struct.pack('>I', v & 0xFFFFFFFF)
    def align4(self):
        while self.pc & 3: self.w(0x0009)
    def ref(self, kind, n):
        self.fix.append((len(self.buf), self.pc, kind, n)); self.w(0)
    def resolve(self):
        for off, pc, kind, n in self.fix:
            t = self.labels[n]
            if kind in ('bra', 'bsr', 'bt', 'bf'):
                disp = (t - (pc + 4)) // 2
                if kind in ('bra', 'bsr'):
                    assert -2048 <= disp < 2048
                    op = (0xA000 if kind == 'bra' else 0xB000) | (disp & 0xFFF)
                else:
                    assert -128 <= disp < 128
                    op = (0x8900 if kind == 'bt' else 0x8B00) | (disp & 0xFF)
            else:                      # ('movl', rn) or 'mova'
                assert t % 4 == 0
                disp = (t - ((pc & ~3) + 4)) // 4
                assert 0 <= disp < 256, (n, disp)
                op = (0xC700 if kind == 'mova' else 0xD000 | (kind[1] << 8)) | disp
            struct.pack_into('>H', self.buf, off, op)
        return bytes(self.buf)

def resolve_w(a):
    fx = [f for f in a.fix if isinstance(f[2], tuple) and f[2][0] == 'movw']
    a.fix = [f for f in a.fix if f not in fx]
    out = bytearray(a.resolve())
    for off, pc, kind, n in fx:
        disp = (a.labels[n] - (pc + 4)) // 2
        assert 0 <= disp < 256 and (a.labels[n] - pc) % 2 == 0
        struct.pack_into('>H', out, off, 0x9000 | kind[1] << 8 | disp)
    return bytes(out)

def MOVI(a, imm, n): a.w(0xE000 | n << 8 | (imm & 0xFF))
def MOV(a, m, n):    a.w(0x6003 | n << 8 | m << 4)
def MOVL_PC(a, lab, n): a.ref(('movl', n), lab)
def MOVA(a, lab):    a.ref('mova', lab)
def MOVW_LD_R0(a, m, n): a.w(0x000D | n << 8 | m << 4)   # mov.w @(r0,Rm),Rn
def MOVW_ST_R0(a, m, n): a.w(0x0005 | n << 8 | m << 4)   # mov.w Rm,@(r0,Rn)
def MOVB_LD_R0(a, m, n): a.w(0x000C | n << 8 | m << 4)   # mov.b @(r0,Rm),Rn
def ADDI(a, imm, n): a.w(0x7000 | n << 8 | (imm & 0xFF))
def CMPEQ_I(a, imm): a.w(0x8800 | (imm & 0xFF))           # cmp/eq #imm,r0
def CMPGE(a, m, n):  a.w(0x3003 | n << 8 | m << 4)        # Rn >= Rm
def SHLL(a, n):      a.w(0x4000 | n << 8)
def DT(a, n):        a.w(0x4010 | n << 8)
def JMP(a, m):       a.w(0x402B | m << 8)
def PUSH(a, m):      a.w(0x2F06 | m << 4)
def POP(a, n):       a.w(0x60F6 | n << 8)
def NOP(a):          a.w(0x0009)
def EXTSB(a, m, n):  a.w(0x600E | n << 8 | m << 4)

def BSR(a, lab):     a.ref('bsr', lab)
def RTS(a):          a.w(0x000B)
def SHLL2(a, n):     a.w(0x4008 | n << 8)
def MOVL_LD_R0(a, m, n): a.w(0x000E | n << 8 | m << 4)   # mov.l @(r0,Rm),Rn
def MOVB_ST_R0(a, m, n): a.w(0x0004 | n << 8 | m << 4)   # mov.b Rm,@(r0,Rn)
def MOVL_AT(a, m, n):    a.w(0x6002 | n << 8 | m << 4)   # mov.l @Rm,Rn
def MOVW_DISP_R0(a, disp, m): a.w(0x8500 | m << 4 | (disp // 2))  # mov.w @(disp,Rm),r0
def ADD(a, m, n):    a.w(0x300C | n << 8 | m << 4)
def CMPEQ(a, m, n):  a.w(0x3000 | n << 8 | m << 4)
def TST(a, m, n):    a.w(0x2008 | n << 8 | m << 4)
def MULSW(a, m, n):  a.w(0x200F | n << 8 | m << 4)
def STS_MACL(a, n):  a.w(0x001A | n << 8)
def ANDI(a, imm):    a.w(0xC900 | (imm & 0xFF))           # and #imm,r0

# Config byte per physical button X,Y,Z,A,B,C,L,R -> action code:
#   0..5 LP,MP,HP,LK,MK,HK  6 DARK FORCE1  7 DARK FORCE2  8 FRIENDSHIP  9 none
ACT = [0x0100, 0x0200, 0x0400, 0x1000, 0x2000, 0x4000,
       0x4400, 0x2200, 0x0040, 0x0080] + [0x0080] * 6
DEF = [0x0010, 0x0020] + [0] * 9 + [0x8000, 0x0008, 0x0004, 0x0002, 0x0001]
BTN_LABELS = [0x0605FE94, 0x0605FE98, 0x0605FE9C, 0x0605FEA0, 0x0605FEA4, 0x0605FEA8,  # X Y Z A B C
              0x0605FC20, 0x0605FC24]                                                # L R
NAMES_P = [0x0605FCB4, 0x0605FCBC, 0x0605FCC4, 0x0605FCCC, 0x0605FCD4, 0x0605FCDC]  # L.PUNCH..
NAMES_D = [0x0605FC28, 0x0605FC34, 0x0605FC40, 0x0605FC4C, 0x0605FC5C, 0x0605FC6C]  # L~~.~~PUNCH..
EXTRA_P = ['D.FORCE1', 'D.FORCE2', 'FRIENDSHP']                    # pause screen (fixed font)
EXTRA_D = ['D~~.~~FORCE1', 'D~~.~~FORCE2', 'F~R~I~E~N~D~S~H~I~P']  # OPTION screen ('~' = -1 px)
# OPTION screen cursor: row y = 64 + 16*row; cursor value v is drawn at 8*v + 2
# (original: row 0 at y=104 used v=12)
CURPOS = bytes(7 + 2 * r for r in range(9))

CFG = 0x060A427A

def build(v):
    v = bytearray(v)
    def off(a): return a - BASE
    def rd32(a): return struct.unpack_from('>I', v, off(a))[0]
    def put(a, data): v[off(a):off(a) + len(data)] = data
    def expect(a, hexs):
        got = bytes(v[off(a):off(a) + len(hexs) // 2])
        assert got == bytes.fromhex(hexs), 'unexpected bytes at %08X: %s' % (a, got.hex())
    def fill(a, end):                                 # pad unused bytes with nop
        assert a <= end, 'region overflow %08X > %08X' % (a, end)
        for q in range(a, end, 2): put(q, b'\x00\x09')
    def strings(a, lst):
        out = []
        for s in lst:
            b = s.encode('ascii') + b'\0'; put(a, b); out.append(a); a += len(b)
        return out, (a + 1) & ~1

    # sanity checks against the original build
    expect(0x06032CA2, 'e400d515')
    expect(0x0603274E, 'e307'); expect(0x06032776, 'e207')
    expect(0x060327A6, 'e305'); expect(0x060327DE, 'e305'); expect(0x06032822, 'e305')
    expect(0x06032848, '7700'); expect(0x0603285C, 'e216')
    expect(0x06032C3A, '7c68'); expect(0x060332A6, '7c0c')
    expect(0x06032A16, 'e440'); expect(0x06033110, 'e406')   # last insns before the draw loops
    assert rd32(0x06032CD8) == 0x06068290

    # ===== region 0x06032D00..0x06032E22: mapping builder, FIND, tables
    a = Asm(0x06032D00)
    a.label('player')
    MOVA(a, 'DEF'); MOV(a, 0, 3); MOVI(a, 0, 0)
    a.label('init')                                   # tbl[k] = DEF[k]
    MOVW_LD_R0(a, 3, 4); MOVW_ST_R0(a, 4, 2)
    ADDI(a, 2, 0); CMPEQ_I(a, 32); a.ref('bf', 'init')
    ADDI(a, 32, 3)                                    # r3 = ACT
    MOVI(a, 0, 6)
    a.label('map')                                    # for each physical button b
    MOV(a, 6, 0); MOVB_LD_R0(a, 1, 4)                 # r4 = cfg[b]
    MOV(a, 6, 0); MOVB_LD_R0(a, 5, 0); SHLL(a, 0); MOV(a, 0, 7)   # r7 = BITIDX[b]*2
    MOV(a, 4, 0); ANDI(a, 15); SHLL(a, 0); MOVW_LD_R0(a, 3, 4)    # r4 = ACT[cfg[b] & 15]
    MOV(a, 7, 0); MOVW_ST_R0(a, 4, 2)                 # tbl[bit] = r4
    ADDI(a, 1, 6); MOV(a, 6, 0); CMPEQ_I(a, 8); a.ref('bf', 'map')
    ADDI(a, 8, 1); ADDI(a, 32, 2)
    EXTSB(a, 1, 0); CMPEQ_I(a, 0x8A); a.ref('bf', 'player')   # until r1 == 0x060A428A
    MOVL_PC(a, 'L_TBL', 4); MOVL_PC(a, 'L_CONS', 0)
    JMP(a, 0); NOP(a)                                 # tail call 0x0600E10C(tbl)
    # FIND(r4 = action, r5 = cfg) -> r0 = label of the button holding it ("-" if none)
    a.label('FIND')
    MOVI(a, 0, 0)
    a.label('f1')
    MOVB_LD_R0(a, 5, 1); CMPEQ(a, 4, 1); a.ref('bt', 'f2')
    ADDI(a, 1, 0); CMPEQ_I(a, 8); a.ref('bf', 'f1')
    a.label('f2')
    SHLL2(a, 0); MOVL_PC(a, 'L_LBL', 1)
    RTS(a); MOVL_LD_R0(a, 1, 0)
    a.align4()
    a.label('L_BITIDX'); a.l(0x06068298)
    a.label('L_CFG');    a.l(CFG)
    a.label('L_TBL');    a.l(0x060B92F4)
    a.label('L_CONS');   a.l(0x0600E10C)
    a.label('L_LBL');    a.l(0)                       # -> LBL, patched below
    a.label('DEF')
    for x in DEF: a.w(x)
    for x in ACT: a.w(x)
    a.label('LBL')
    for x in BTN_LABELS: a.l(x)
    a.l(0)                                            # [8] = "-", patched below
    codeA = bytearray(a.resolve())
    struct.pack_into('>I', codeA, a.labels['L_LBL'] - 0x06032D00, a.labels['LBL'])
    put(0x06032D00, codeA)
    (dash,), p = strings(0x06032D00 + len(codeA), ['-'])
    put(a.labels['LBL'] + 32, struct.pack('>I', dash))
    fill(p, 0x06032E22)
    put(0x06032CFC, b'\x00\x09\x00\x09')              # old literal, now unused
    FIND = a.labels['FIND']

    # entry stub at the original address 0x06032CA2 (pool from 0x06032CBC belongs to others)
    s = Asm(0x06032CA2); s.labels.update(a.labels)
    MOVL_PC(s, 'L_BITIDX', 5); MOVL_PC(s, 'L_CFG', 1); MOVL_PC(s, 'L_TBL', 2)
    s.ref('bra', 'player'); NOP(s)
    sb = s.resolve(); put(0x06032CA2, sb); fill(0x06032CA2 + len(sb), 0x06032CBC)

    # ===== draw loops (both config screens): 9 rows via helper(row, p1, name, p2)
    def draw_loop(org, helper, after, names, extra, set_r8):
        d = Asm(org)
        d.labels.update({'FIND': FIND, 'HELPER': helper, 'AFTER': after})
        ADDI(d, 8, 15)                                # drop the 2 pending stack args
        MOVI(d, 0, 9)
        d.label('L')
        MOV(d, 9, 4); MOVL_PC(d, 'C', 5); BSR(d, 'FIND'); NOP(d)
        MOV(d, 0, 10)                                 # r10 = P1 label
        MOV(d, 9, 4); MOVL_PC(d, 'C', 5); ADDI(d, 8, 5); BSR(d, 'FIND'); NOP(d)
        MOV(d, 0, 7)                                  # r7 = P2 label
        MOV(d, 9, 0); SHLL2(d, 0); MOVL_PC(d, 'N', 1); MOVL_LD_R0(d, 1, 6)  # r6 = name
        MOV(d, 10, 5); BSR(d, 'HELPER'); MOV(d, 9, 4)
        ADDI(d, 1, 9); MOV(d, 9, 0); CMPEQ_I(d, 9); d.ref('bf', 'L')
        if set_r8: MOVL_PC(d, 'CUR', 8)               # code after the loop expects r8
        d.ref('bra', 'AFTER'); NOP(d)
        d.align4()
        d.label('C'); d.l(CFG)
        d.label('N'); d.l(0)
        if set_r8: d.label('CUR'); d.l(0x060B9347)
        d.label('NAMES')
        for x in names: d.l(x)
        for i in range(3): d.l(0)
        code = bytearray(d.resolve())
        ptrs, q = strings(org + len(code), extra)
        nb = d.labels['NAMES'] - org
        for i, x in enumerate(ptrs): struct.pack_into('>I', code, nb + 24 + 4 * i, x)
        struct.pack_into('>I', code, d.labels['N'] - org, d.labels['NAMES'])
        put(org, code)
        return q

    # OPTION screen: loop replaces 0x06032A18..0x06032BAF, keeping its pool 0x06032B58..0x06032BA7
    q = draw_loop(0x06032A18, 0x06032C04, 0x06032BB0, NAMES_D, EXTRA_D, True)
    curpos_at = q
    put(curpos_at, CURPOS); q = (q + len(CURPOS) + 1) & ~1
    fill(q, 0x06032B58)
    fill(0x06032BA8, 0x06032BB0)
    put(0x06032CD8, struct.pack('>I', curpos_at))     # cursor position table
    # pause screen: loop replaces 0x06033112..0x06033243
    q = draw_loop(0x06033112, 0x06033274, 0x06033244, NAMES_P, EXTRA_P, False)
    fill(q, 0x06033244)
    # row y positions: OPTION screen 104+16r -> 64+16r, pause screen 12+2r -> 7+2r
    put(0x06032C3A, bytes.fromhex('7c40'))
    put(0x060332A6, bytes.fromhex('7c07'))

    # ===== menu input: 9 rows, every row assigned by pressing a button (incl. L/R)
    put(0x0603274E, bytes.fromhex('e308'))            # cursor wraps 0..8
    put(0x06032776, bytes.fromhex('e208'))
    put(0x060327A6, bytes.fromhex('e37f'))            # left/right value cycling: never
    put(0x060327DE, bytes.fromhex('e37f'))
    put(0x06032822, bytes.fromhex('e37f'))            # buttons always go to the assign path
    put(0x06032848, bytes.fromhex('77c0'))            # also accept L (0x80) / R (0x40)
    h = Asm(0x0603285C); h.labels['DONE'] = 0x0603298A
    MOVI(h, 22, 1); MULSW(h, 1, 11); STS_MACL(h, 1); ADD(h, 12, 1)
    MOVW_DISP_R0(h, 14, 1); MOV(h, 0, 3)              # r3 = newly pressed (menu bits)
    MOVA(h, 'MASKS'); MOV(h, 0, 2); MOVI(h, 0, 13)
    h.label('ml')
    MOV(h, 13, 0); SHLL(h, 0); MOVW_LD_R0(h, 2, 1); TST(h, 1, 3); h.ref('bf', 'got')
    ADDI(h, 1, 13); MOV(h, 13, 0); CMPEQ_I(h, 8); h.ref('bf', 'ml')
    h.label('out')
    h.ref('bra', 'DONE'); NOP(h)
    h.label('got')                                    # r13 = button b, r14 = action row a
    MOVL_AT(h, 15, 5); ADD(h, 8, 5)                   # r5 = cfg of this player
    MOV(h, 13, 0); MOVB_LD_R0(h, 5, 6)                # r6 = old action of b
    CMPEQ(h, 14, 6); h.ref('bt', 'out')
    MOVI(h, 0, 0)
    h.label('sl')                                     # whoever had a gets b's old action
    MOVB_LD_R0(h, 5, 1); CMPEQ(h, 14, 1); h.ref('bf', 'ns')
    MOVB_ST_R0(h, 6, 5)
    h.label('ns')
    ADDI(h, 1, 0); CMPEQ_I(h, 8); h.ref('bf', 'sl')
    MOV(h, 13, 0); MOVB_ST_R0(h, 14, 5)               # cfg[b] = a
    h.ref('bra', 'DONE'); NOP(h)
    h.align4()
    h.label('MASKS')
    for x in (0x0100, 0x0200, 0x0400, 0x1000, 0x2000, 0x4000, 0x0080, 0x0040): h.w(x)
    # --- v12: HOLD (entered by bra from 0x060327CC; r11 = player, r12 = pads,
    #     r14 = cursor row, r8 = cfg base, @r15 = player*8), exits to 0x06032804
    h.labels['RIGHTDONE'] = 0x06032804
    h.label('HOLD')
    MOVI(h, 22, 0); MULSW(h, 11, 0); STS_MACL(h, 0); ADD(h, 12, 0)
    MOVW_DISP_R0(h, 10, 0)                            # r0 = held (menu bits)
    MOVL_PC(h, 'TIMP', 1); ADD(h, 11, 1)              # r1 = &timer[player]
    h.w(0xC801)                                       # tst #1,r0 (RIGHT held?)
    h.ref('bf', 'hheld')
    MOVI(h, 0, 0); h.ref('bra', 'RIGHTDONE'); h.w(0x2100)   # timer = 0 (mov.b r0,@r1)
    h.label('hheld')
    h.w(0x6010)                                       # mov.b @r1,r0
    ADDI(h, 1, 0); CMPEQ_I(h, 62); h.ref('bt', 'hdone')   # saturate at 61
    h.w(0x2100)                                       # mov.b r0,@r1
    CMPEQ_I(h, 60); h.ref('bf', 'hdone')
    MOVL_AT(h, 15, 5); ADD(h, 8, 5); MOVI(h, 8, 2); MOVI(h, 9, 3)
    h.label('hl')
    h.w(0x6150)                                       # mov.b @r5,r1
    CMPEQ(h, 14, 1); h.ref('bf', 'hn')
    h.w(0x2530)                                       # mov.b r3,@r5
    h.label('hn')
    DT(h, 2); h.ref('bf', 'hl2'); h.ref('bra', 'hsnd'); NOP(h)
    h.label('hl2')
    h.ref('bra', 'hl'); ADDI(h, 1, 5)
    h.label('hsnd')
    MOVL_PC(h, 'SNDP', 1); JMP_SUB = 0x410B; h.w(JMP_SUB); MOVI(h, 2, 4)   # jsr @r1 ; mov #2,r4
    h.label('hdone')
    h.ref('bra', 'RIGHTDONE'); NOP(h)
    # --- v12: LBLCOL(r0 = value, r5 = default, r7 = row id) -> r6 = label palette
    h.label('LBLCOL')
    CMPEQ(h, 5, 0); h.w(0x0129)                       # movt r1 (1 = default)
    h.w(0x60E0)                                       # mov.b @r14,r0 (cursor)
    CMPEQ(h, 7, 0); h.w(0x0629)                       # movt r6
    ADDI(h, 38, 6); TST(h, 1, 1); h.ref('bt', 'lret')
    ADDI(h, -26, 6)
    h.label('lret')
    RTS(h); NOP(h)
    h.align4()
    h.label('TIMP'); h.l(0x060C1884)
    h.label('SNDP'); h.l(0x0604359E)
    # --- v13 data
    h.label('STARS5'); h.l(0); [h.l(rd32(0x06068218 + 4 * i)) for i in range(4)]
    h.label('NEWSPD'); h.w(0x0000); h.w(0x0607); h.w(0x0700); h.w(0x0607); h.w(0x080A)
    h.label('SPD2'); h.w(0x0000); h.w(0x0607); h.w(0x0000)
    h.label('EMPTY4'); h.w(0xA7A7); h.w(0xA7A7); h.w(0x0000)
    SPDTXT = [b'NORMAL', b'TURBO', b'TURBO+1', b'TURBO+2', b'TURBO+3']
    for k, txt in enumerate(SPDTXT):
        h.label('SPDS%d' % k); h.buf += txt + bytes(1)
    if len(h.buf) % 2: h.buf += bytes(1)
    hc = h.resolve(); put(0x0603285C, hc); fill(0x0603285C + len(hc), 0x0603298A)
    assert 0x0603285C + len(hc) <= 0x0603298A, hex(0x0603285C + len(hc))
    HOLD = h.labels['HOLD']; LBLCOL = h.labels['LBLCOL']
    for k in range(5): put(h.labels['STARS5'] + 4 * k, struct.pack('>I', h.labels['SPDS%d' % k]))

    # ===== character select: skip the NORMAL/TURBO/AUTO prompt
    assert rd32(0x0606DA64) == 0x0604C098 and rd32(0x0606DA6C) == 0x0604C2A0
    assert rd32(0x0606DA70) == 0x0604C39A
    expect(0x0604C098, 'd10b7ffc')                    # original type-0 dispatcher
    expect(0x0604C160, '6073')                        # confirm path: mov r7,r0
    expect(0x0604C11E, '4f127ffc')                    # its frame: sts.l macl,@-r15; add #-4,r15
    st = Asm(0x0604C098); st.labels['CONFIRM'] = 0x0604C160
    st.w(0x4F12)                                      # sts.l macl,@-r15   (same frame as 0x0604C11A)
    ADDI(st, -4, 15)
    MOVI(st, 1, 0); st.w(0x8047)                      # mov.b r0,@(7,r4): cursor = 1 (TURBO)
    st.ref('bra', 'CONFIRM'); MOVI(st, 4, 7)          # confirm expects r7 = 4
    sc = st.resolve(); put(0x0604C098, sc); fill(0x0604C098 + len(sc), 0x0604C0B4)
    put(0x0606DA6C, struct.pack('>I', 0x0604C39A))    # second picker: no menu, NORMAL

    # ===== VERSUS pre-match screen: skip the handicap question
    expect(0x0604B544, '23a88f22')                    # P1: tst r10,r3 ; bf/s 0x0604B58E
    expect(0x0604B54A, '85b7')                        # P1 block start
    expect(0x0604B590, 'c8028b24')                      # P2: tst #2,r0 ; bf 0x0604B5DE
    expect(0x0604B594, '922f')                        # P2 block start
    expect(0x0604B3EA, 'e314')                        # mov #20,r3 (post-confirm delay)
    assert rd32(0x0604B624) == 0x06094124 and rd32(0x0604B628) == 0x06041438
    assert rd32(0x0604B62C) == 0x0609440C
    def hc_block(org, end, player_lit, flag, val_reg):
        b = Asm(org)
        b.labels.update({'PL': player_lit, 'FN': 0x0604B628})
        MOVL_PC(b, 'PL', 4); MOVL_PC(b, 'FN', 2)
        b.w(0x420B); NOP(b)                           # jsr @r2: original confirm effect
        MOVI(b, 3, 0); b.w(0x2000 | val_reg << 8)     # mov.b r0,@Rn: handicap = 3 (4 stars)
        b.w(0x60C0)                                   # mov.b @r12,r0
        b.w(0xCB00 | flag)                            # or #flag,r0
        b.w(0x2C00)                                   # mov.b r0,@r12: confirmed
        code = b.resolve(); put(org, code); fill(org + len(code), end)
    hc_block(0x0604B54A, 0x0604B58E, 0x0604B624, 1, 14)   # P1: r14 = 0x060A4302
    hc_block(0x0604B594, 0x0604B5DE, 0x0604B62C, 2, 13)   # P2: r13 = 0x060A4303
    put(0x0604B3EA, bytes.fromhex('e301'))            # post-confirm delay 20 -> 1 frame

    # ===== hide the handicap stars
    expect(0x0604B456, '2f164e0be430')                # mov.l r1,@-r15 ; jsr @r14 ; mov #48,r4
    expect(0x0604B490, '2f164e0be536')                # mov.l r1,@-r15 ; jsr @r14 ; mov #54,r5
    put(0x0604B458, bytes.fromhex('0009'))
    put(0x0604B492, bytes.fromhex('0009'))

    # ===== VERSUS RESULT screen: CONTINUE first and default
    assert rd32(0x060404DC) == 0x001A0429 and rd32(0x060404E0) == 0x001A042A
    assert rd32(0x06040610) == 0x060A4314
    expect(0x06040596, '60308800')                    # mov.b @r3,r0 ; cmp/eq #0,r0
    expect(0x0604059E, '8801')                        # cmp/eq #1,r0
    expect(0x060405AE, '624f')                        # exts.w r4,r2
    expect(0x060405B6, '624f')                        # exts.w r4,r2 (redundant, r2 already 0)
    expect(0x060405C2, 'd316')                        # r3 is reloaded only here
    put(0x060404DC, struct.pack('>I', 0x001A042A))    # left slot  (x=76):  CONTINUE
    put(0x060404E0, struct.pack('>I', 0x001A0429))    # middle slot (x=156): SELECT
    put(0x06040598, bytes.fromhex('8801'))            # cursor 1 -> SELECT path
    put(0x0604059E, bytes.fromhex('8800'))            # cursor 0 -> CONTINUE path
    put(0x060405B6, bytes.fromhex('2340'))            # SELECT path: cursor = 0 (r3 = 0x060A4314, r4 = 0)
    expect(0x060404C6, '009c'); expect(0x0606B19C, '00340084')
    put(0x060404C6, bytes.fromhex('00a4'))            # SELECT label x 156 -> 164
    put(0x0606B19E, bytes.fromhex('008c'))            # bat for SELECT 132 -> 140

    # ===== v8: stage select
    expect(0x0604B772, '6033204bc8408d04')            # mov r3,r0; or r4,r0; tst #64,r0; bt/s
    put(0x0604B772, bytes.fromhex('60636008c880'))    # mov r6,r0; swap.b r0,r0; tst #0x80,r0 (START)
    expect(0x0604B838, '7700')
    put(0x0604B838, bytes.fromhex('77c0'))            # L/R also confirm
    expect(0x0604B7AE, '600d622d202bc880')            # extu.w r0; extu.w r2; or r2,r0; tst #128
    put(0x0604B7AE, bytes.fromhex('202b62672029'))    # or r2,r0; not r6,r2; and r2,r0
    expect(0x0604B7E6, 'de1b605020088916e300')
    put(0x0604B7E8, bytes.fromhex('e300a0172530'))    # mov #0,r3; bra 0x0604B81C; mov.b r3,@r5
    assert rd32(0x0606D98C) == 0x0604B870
    put(0x0606D98C, struct.pack('>I', 0x0604B8E6))    # dead decel state -> post-confirm state

    # ===== v8: character colour by attack
    expect(0x0604B870, '4f22')
    a = Asm(0x0604B870)                               # ATKSEL(r5 = player struct) -> r0, T = (r0 == 0)
    a.ref(('movw', 0), 'P291'); MOVB_LD_R0(a, 5, 0)   # r0 = player index
    MOVI(a, 22, 1); a.w(0x210E); STS_MACL(a, 0)       # mulu.w r0,r1 ; r0 = idx*22
    MOVL_PC(a, 'GNEW', 1); MOVW_LD_R0(a, 1, 0)        # r0 = game-mapped new presses
    a.ref(('movw', 1), 'M7700'); a.w(0x2019)          # and r1,r0
    a.ref(('movw', 1), 'C4400'); CMPEQ(a, 1, 0); a.ref('bt', 'Z')
    a.ref(('movw', 1), 'C2200'); CMPEQ(a, 1, 0); a.ref('bf', 'E')
    a.label('Z'); MOVI(a, 0, 0)
    a.label('E'); RTS(a); TST(a, 0, 0)
    for n, val in (('P291', 0x0291), ('M7700', 0x7700), ('C4400', 0x4400), ('C2200', 0x2200)):
        a.label(n); a.w(val)
    a.align4(); a.label('GNEW'); a.l(0x060A43F2)
    code = resolve_w(a)
    assert 0x0604B870 + len(code) <= 0x0604B8E6
    put(0x0604B870, code)
    expect(0x0604BC6E, '922d22d88b21')                # mov.w 7700,r2; tst r13,r2; bf confirm
    put(0x0604BC6E, struct.pack('>H', 0xB000 | (((0x0604B870 - 0x0604BC72) // 2) & 0xFFF)) + bytes.fromhex('65e3'))  # bsr ATKSEL; mov r14,r5
    expect(0x0604BDD0, '93742fc62fb66c532fa62c394f224f12b0a8')
    b = bytearray()
    b += bytes.fromhex('2fc62fb62fa64f224f12')       # push r12,r11,r10,pr,macl (same order)
    b += struct.pack('>H', 0xB000 | (((0x0604B870 - (0x0604BDDA + 4)) // 2) & 0xFFF))   # bsr ATKSEL
    b += bytes.fromhex('6543')                        # mov r4,r5
    b += bytes.fromhex('6c03')                        # mov r0,r12
    put(0x0604BDD0, bytes(b))

    # ===== v9: secret codes on START instead of L
    expect(0x0604C0B6, '0080'); expect(0x0604BFFE, '925a'); expect(0x0604C02C, '9343')
    put(0x0604C0B6, bytes.fromhex('8000'))
    expect(0x0604BE44, '600dc880')                    # extu.w r0,r0 ; tst #128,r0
    put(0x0604BE44, bytes.fromhex('6008'))            # swap.b r0,r0

    # ===== v12: RIGHT-hold hook and OPTION label colours
    expect(0x060327CC, 'e016')                        # mov #22,r0 (start of dead RIGHT branch)
    def bra_to(src, dst): return struct.pack('>H', 0xA000 | (((dst - (src + 4)) // 2) & 0xFFF))
    def bsr_to(src, dst): return struct.pack('>H', 0xB000 | (((dst - (src + 4)) // 2) & 0xFFF))
    put(0x060327CC, bra_to(0x060327CC, HOLD) + bytes.fromhex('0009'))
    expect(0x060324C6, '60e088038f027f08a001e60de60c')     # TURBO label colour
    put(0x060324C6, bytes.fromhex('7f08' '84c3' 'e500') + bsr_to(0x060324CC, LBLCOL) + bytes.fromhex('e703' '0009' '0009'))
    #   add #8,r15; mov.b @(3,r12),r0; mov #0,r5; bsr LBLCOL; mov #3,r7; nop; nop
    expect(0x06032566, '60e088028b01a001e60de60c')         # DAMAGE label colour
    put(0x06032566, bytes.fromhex('84c2' 'e501') + bsr_to(0x0603256A, LBLCOL) + bytes.fromhex('e702' '0009' '0009'))
    #   mov.b @(2,r12),r0; mov #1,r5; bsr LBLCOL; mov #2,r7; nop; nop

    # ===== v13: SPEED with 0-star (normal) level
    assert bytes(v[off(0x06064668):off(0x06064668) + 8]) == bytes.fromhex('0006070800060700')
    expect(0x0600D24E, '215022e0'); put(0x0600D250, bytes.fromhex('2250'))   # default level 1 (r5 = 1)
    expect(0x060681EC, '08020404'); put(0x060681EF, bytes([5]))
    assert rd32(0x060325B8) == 0x06068218; put(0x060325B8, struct.pack('>I', h.labels['STARS5']))
    expect(0x060324CA, 'e500'); put(0x060324CA, bytes.fromhex('e501'))      # LBLCOL default = 1
    for site, pool in ((0x0604C186, 0x0604C1D4), (0x0604C276, 0x0604C2D4)):
        expect(site, '6630666c26688904606388018d0175017501')
        assert rd32(pool) == 0x06064668
        put(site, bytes.fromhex('6053' 'c901' '6503' '4008' '350c' '6030' '350c' '0009' '0009'))
        #   mov r5,r0; and #1,r0; mov r0,r5; shll2 r0; add r0,r5; mov.b @r3,r0; add r0,r5; nop; nop
        put(pool, struct.pack('>I', h.labels['NEWSPD']))
    assert rd32(0x06018A5C) == 0x0606466C; put(0x06018A5C, struct.pack('>I', h.labels['SPD2']))
    expect(0x0605FAD8, b'    TURBO ~~SPEED'.hex() + '00')
    put(0x0605FAD8, b'          ~~SPEED')
    expect(0x060324E8, 'e60ae609'); put(0x060324E8, bytes.fromhex('e611e610'))   # value colour 17/16
    return bytes(v)

def _tables():
    edc = []
    for i in range(256):
        e = i
        for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
        edc.append(e)
    f = [0] * 256; b = [0] * 256
    for i in range(256):
        j = (i << 1) ^ (0x11D if i & 0x80 else 0)
        f[i] = j & 0xFF; b[i ^ j & 0xFF] = i
    return edc, f, b
EDC_T, ECC_F, ECC_B = _tables()

def edc(data):
    e = 0
    for x in data: e = (e >> 8) ^ EDC_T[(e ^ x) & 0xFF]
    return e

def ecc_pq(sector, major, minor, mmult, minc, out_off):
    size = major * minor
    for m in range(major):
        index = (m >> 1) * mmult + (m & 1)
        a = b = 0
        for _ in range(minor):
            t = sector[0xC + index]
            index += minc
            if index >= size: index -= size
            a ^= t; b ^= t; a = ECC_F[a]
        a = ECC_B[ECC_F[a] ^ b]
        sector[out_off + m] = a
        sector[out_off + m + major] = a ^ b

def fix_mode1(sector):
    struct.pack_into('<I', sector, 0x810, edc(sector[0:0x810]))
    sector[0x814:0x81C] = bytes(8)
    ecc_pq(sector, 86, 24, 2, 86, 0x81C)   # P
    ecc_pq(sector, 52, 43, 86, 88, 0x8C8)  # Q

def main():
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, 'rb') as f:
        # verify EDC/ECC implementation on an untouched sector first
        f.seek(16 * 2352); s = bytearray(f.read(2352)); orig = bytes(s)
        fix_mode1(s); assert bytes(s) == orig, 'EDC/ECC self-test failed'
        vb = b''
        for i in range((V_SIZE + 2047) // 2048):
            f.seek((V_LBA + i) * 2352 + 16); vb += f.read(2048)
    vb = vb[:V_SIZE]
    assert vb[0x52CB4:0x52CBB] == b'L.PUNCH', 'not the expected V.BIN'
    nv = build(vb)
    open('V_patched_v15.BIN', 'wb').write(nv)
    if src != dst: shutil.copyfile(src, dst)
    changed = 0
    with open(dst, 'r+b') as f:
        for i in range((V_SIZE + 2047) // 2048):
            a, b = i * 2048, min(i * 2048 + 2048, V_SIZE)
            if vb[a:b] == nv[a:b]: continue
            f.seek((V_LBA + i) * 2352); s = bytearray(f.read(2352))
            s[16 + 0:16 + (b - a)] = nv[a:b]
            fix_mode1(s)
            f.seek((V_LBA + i) * 2352); f.write(s); changed += 1
    print('sectors rewritten:', changed)

if __name__ == '__main__':
    main()
