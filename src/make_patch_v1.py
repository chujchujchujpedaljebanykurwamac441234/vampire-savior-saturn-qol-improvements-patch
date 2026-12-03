"""
Vampire Savior (Saturn, JP, T-1229G V1.000) - L/R remap patch.

Lets the L and R buttons be assigned any attack (LP/MP/HP/LK/MK/HK) in
OPTION -> BUTTON CONFIG, in addition to the original DARK FORCE1/2,
FRIEND SHIP and NONE shortcuts.

How the original works (V.BIN, loaded at 0x0600D000):
  config RAM 0x060A427A (P1) / 0x060A4282 (P2), 8 bytes each:
    [0..5] LP,MP,HP,LK,MK,HK -> physical button index 0..5 (X,Y,Z,A,B,C)
    [6] L, [7] R             -> 6=DARK FORCE1 7=DARK FORCE2 8=FRIEND SHIP 9=NONE
  0x06032CA2 turns that into a 16-word table at 0x060B92F4 (+32 for P2):
    tbl[BITIDX[button]] = action bits; BITIDX table at 0x06068298
  For L/R it used a hard-coded compare chain (6..9 only).

The patch:
  * rewrites 0x06032CA2 as a table-driven loop: L/R value v (6..15) gives
    action ACT[v]; 10..15 = LP..HK
  * menu wrap for the L/R rows 6..9 -> 6..15
  * new label table (used by both config screens) with padded attack names;
    the OPTION-mode screen now shows plain "DARK FORCE1" instead of the
    kerned "DARK ~~FORCE1" variant

Usage: python make_patch.py <original Track 01.bin> <output Track 01.bin>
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
            if kind in ('bra', 'bt', 'bf'):
                disp = (t - (pc + 4)) // 2
                if kind == 'bra':
                    assert -2048 <= disp < 2048; op = 0xA000 | (disp & 0xFFF)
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

ACT = [0x0100, 0x0200, 0x0400, 0x1000, 0x2000, 0x4000,   # 0..5  LP..HK (face rows)
       0x4400, 0x2200, 0x0040, 0x0080,                   # 6..9  DF1, DF2, FRIENDSHIP, NONE
       0x0100, 0x0200, 0x0400, 0x1000, 0x2000, 0x4000]   # 10..15 LP..HK on L/R
DEF = [0x0010, 0x0020] + [0] * 9 + [0x8000, 0x0008, 0x0004, 0x0002, 0x0001]
LR_NAMES = ['  L.PUNCH  ', '  M.PUNCH  ', '  H.PUNCH  ',
            '  L.KICK   ', '  M.KICK   ', '  H.KICK   ']

def build(v):
    v = bytearray(v)
    def off(a): return a - BASE
    def rd32(a): return struct.unpack_from('>I', v, off(a))[0]
    def put(a, data): v[off(a):off(a) + len(data)] = data
    def expect(a, data):
        got = bytes(v[off(a):off(a) + len(data)])
        assert got == data, 'unexpected bytes at %08X: %s' % (a, got.hex())

    # sanity: make sure this is the expected build
    expect(0x06032CA2, bytes.fromhex('e400d515'))
    expect(0x060327C6, bytes.fromhex('e309')); expect(0x060327F6, bytes.fromhex('e309'))
    expect(0x06032836, bytes.fromhex('e209'))
    assert rd32(0x0603338C) == 0x060682AC

    # --- main region 0x06032CFC..0x06032E21
    a = Asm(0x06032D00)
    # registers: r1 cfg ptr, r2 tbl ptr, r3 DEF/ACT, r5 BITIDX, r6 i, r4/r7 temp
    a.label('player')
    MOVA(a, 'DEF'); MOV(a, 0, 3)                      # r3 = DEF
    MOVI(a, 0, 0)
    a.label('init')                                   # tbl[k] = DEF[k]
    MOVW_LD_R0(a, 3, 4); MOVW_ST_R0(a, 4, 2)
    ADDI(a, 2, 0); CMPEQ_I(a, 32); a.ref('bf', 'init')
    ADDI(a, 32, 3)                                    # r3 = ACT
    MOVI(a, 0, 6)
    a.label('map')                                    # i = 0..7
    MOV(a, 6, 0); MOVB_LD_R0(a, 1, 4)                 # r4 = v = cfg[i]
    MOVI(a, 6, 0); CMPGE(a, 0, 6); a.ref('bt', 'lr')  # i >= 6 ?
    MOV(a, 4, 0); MOVB_LD_R0(a, 5, 0)                 # face: bit = BITIDX[v]
    a.ref('bra', 'store'); MOV(a, 6, 4)               #       act = ACT[i]
    a.label('lr')
    MOV(a, 6, 0); MOVB_LD_R0(a, 5, 0)                 # L/R:  bit = BITIDX[i], act = ACT[v]
    a.label('store')
    SHLL(a, 0); MOV(a, 0, 7)                          # r7 = bit*2
    MOV(a, 4, 0); SHLL(a, 0); MOVW_LD_R0(a, 3, 4)     # r4 = ACT[idx]
    MOV(a, 7, 0); MOVW_ST_R0(a, 4, 2)                 # tbl[bit] = r4
    ADDI(a, 1, 6); MOV(a, 6, 0); CMPEQ_I(a, 8); a.ref('bf', 'map')
    ADDI(a, 8, 1); ADDI(a, 32, 2)
    EXTSB(a, 1, 0); CMPEQ_I(a, 0x8A); a.ref('bf', 'player')   # r1 == 0x060A428A -> done
    MOVL_PC(a, 'L_TBL', 4)
    MOVL_PC(a, 'L_CONS', 0)
    JMP(a, 0); NOP(a)                                 # tail call 0x0600E10C(r4)
    a.align4()
    a.label('L_BITIDX'); a.l(0x06068298)
    a.label('L_CFG');    a.l(0x060A427A)
    a.label('L_TBL');    a.l(0x060B92F4)
    a.label('L_CONS');   a.l(0x0600E10C)
    a.label('DEF')
    for x in DEF: a.w(x)
    for x in ACT: a.w(x)
    a.label('LABELS')
    labels_at = a.pc
    for i in range(16): a.l(0)                        # filled below
    code = a.resolve()
    end = 0x06032D00 + len(code)
    # --- small region at 0x06032CA2..0x06032CBB: new entry + one name string
    stub = Asm(0x06032CA2)
    stub.labels.update(a.labels)
    MOVL_PC(stub, 'L_BITIDX', 5)
    MOVL_PC(stub, 'L_CFG', 1)
    MOVL_PC(stub, 'L_TBL', 2)
    stub.ref('bra', 'player'); NOP(stub)
    sb = stub.resolve()
    put(0x06032CA2, sb)
    str_slots = [0x06032CA2 + len(sb)]
    assert str_slots[0] + 12 <= 0x06032CBC
    # strings after the label table
    p = end
    while len(str_slots) < 6:
        str_slots.append(p); p += 12
    assert p <= 0x06032E22, 'out of space: %08X' % p
    put(0x06032D00, code)
    put(0x06032CFC, b'\x00\x09\x00\x09')               # old literal, now unused
    for slot, name in zip(str_slots, LR_NAMES):
        s = name.encode('ascii') + b'\0'; assert len(s) == 12
        put(slot, s)
    # label table: 0..9 copied from the original, 10..15 -> new strings
    tbl = [rd32(0x060682AC + 4 * i) for i in range(10)] + str_slots
    put(labels_at, b''.join(struct.pack('>I', x) for x in tbl))
    # wipe leftover bytes of the old function (never executed)
    for q in range(p, 0x06032E22, 2): put(q, b'\x00\x09')

    # --- both config screens (pause menu + OPTION mode) use the new label table
    assert rd32(0x06032B80) == 0x06068268
    put(0x0603338C, struct.pack('>I', labels_at))
    put(0x06032B80, struct.pack('>I', labels_at))
    # --- menu input: L/R value range 6..9 -> 6..15
    put(0x060327C6, bytes.fromhex('e30f'))
    put(0x060327F6, bytes.fromhex('e30f'))
    put(0x06032836, bytes.fromhex('e20f'))
    return bytes(v), labels_at, p

# ------------------------------------------------------- CD sector EDC / ECC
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
    nv, labels_at, endp = build(vb)
    print('label table at %08X, patch area used up to %08X' % (labels_at, endp))
    open('V_patched.BIN', 'wb').write(nv)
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
