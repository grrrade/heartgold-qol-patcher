import struct

BASE = 0x022378C0

def read_overlay(rom):
    fat, _, table, _ = struct.unpack_from("<4I", rom, 0x48)
    entry = table + 32 * 12
    number, base, size, bss, _, _, file_id, flags = struct.unpack_from("<8I", rom, entry)
    start, end = struct.unpack_from("<II", rom, fat + 8 * file_id)
    assert (number, base, size, bss, flags >> 24) == (12, BASE, 0x37380, 0, 1)
    assert flags & 0xFFFFFF == end - start
    return entry, fat + 8 * file_id, start, end


def decode(data):
    footer, extra = struct.unpack_from("<II", data, len(data) - 8)
    src = len(data) - (footer >> 24)
    limit = len(data) - (footer & 0xffffff)
    out = bytearray(data) + bytearray(extra)
    dst = len(out)
    while src > limit and dst > limit:
        src -= 1
        flags = data[src]
        for bit in range(7, -1, -1):
            if dst <= limit:
                break
            src -= 1
            if flags & (1 << bit):
                b = data[src]
                src -= 1
                dist = ((b & 15) << 8) + data[src] + 3
                for _ in range((b >> 4) + 3):
                    dst -= 1
                    out[dst] = out[dst + dist]
            else:
                dst -= 1
                out[dst] = data[src]
    assert src == dst == limit
    return out


def branch(addr, target, condition=None):
    delta = (target - addr - 4) // 2
    assert (target - addr) % 2 == 0
    if condition is None:
        assert -1024 <= delta <= 1023
        return 0xe000 | (delta & 2047)
    assert -128 <= delta <= 127
    return 0xd000 | condition << 8 | (delta & 255)


def edits():
    # The retail base yield divided by seven is already in r0, zero-extended.
    # Store max(1,base) and max(1,base//2) in the existing two EXP fields.
    yield 0x0223e79c, "002920d044080199201cb4f6f8e8291c9c310860", [
        0x0841,                                # lsrs r1,r0,#1
        branch(0x223e79e, 0x223e7a2, 1),       # bne half_ready
        0x2101,                                # movs r1,#1
        0x2800,                                # cmp r0,#0
        branch(0x223e7a4, 0x223e7a8, 1),       # bne full_ready
        0x2001,                                # movs r0,#1
        0x359c, 0x6028, 0x6069,                # adds r5,#156; str r0,[r5]; str r1,[r5,#4]
        branch(0x223e7ae, 0x223e80e),          # return through retail epilogue
    ]
    # Reuse the retail GetMonData call with MON_DATA_IS_EGG. HP and level
    # remain guarded in STATE_GET_EXP_START. Preserve r6 = current mon.
    yield 0x022458dc, "0621", [0x214c]
    yield 0x022458e6, "0004000c0121", [
        0x2800,                                 # cmp r0,#0
        branch(0x22458e8, 0x224590c, 1),        # egg: advance party iterator
        branch(0x22458ea, 0x224591a),           # other: enter retail state machine
    ]
    # TST still uses the retail participant mask for this opponent.
    # Reserve takes the existing half field, with the local total still zero.
    yield 0x02245a4a, "03d0", [branch(0x2245a4a, 0x2245a5a, 0)]
    # Participant stores the full field and skips the held-Exp.-Share addition.
    yield 0x02245a52, "0e90", [branch(0x2245a52, 0x2245a66)]


def apply_edits(buf):
    out = bytearray(buf)
    for addr, old_hex, words in edits():
        offset = addr - BASE
        old = bytes.fromhex(old_hex)
        new = struct.pack("<" + "H" * len(words), *words)
        assert len(old) == len(new) and out[offset:offset+len(old)] == old
        out[offset:offset+len(old)] = new
    return out


def repack(original_data, target):
    """Keep each original BLZ token if it still represents the desired bytes."""
    footer, _ = struct.unpack_from("<II", original_data, len(original_data) - 8)
    src = len(original_data) - (footer >> 24)
    limit = len(original_data) - (footer & 0xffffff)
    pos = len(target)
    tokens = []
    while src > limit:
        src -= 1
        flags = original_data[src]
        for bit in range(7, -1, -1):
            if pos == limit:
                break
            src -= 1
            if not (flags & (1 << bit)):
                pos -= 1
                tokens.append((0, target[pos:pos+1]))
                continue
            b = original_data[src]
            src -= 1
            length = 3 + (b >> 4)
            distance = ((b & 15) << 8) + original_data[src] + 3
            pos -= length
            chunk = target[pos:pos+length]
            if target[pos+distance:pos+distance+length] != chunk:
                start = target.find(chunk, pos+3, pos+4098+length)
                distance = start-pos if start >= 0 else 0
            if 3 <= distance <= 4098:
                token = ((length-3) << 12) | (distance-3)
                tokens.append((1, token.to_bytes(2, "big")))
            else:
                tokens.extend((0, bytes([value])) for value in reversed(chunk))
    assert pos == src == limit
    stream = bytearray()
    for first in range(0, len(tokens), 8):
        group = tokens[first:first+8]
        stream.append(sum(kind << (7-i) for i, (kind, _) in enumerate(group)))
        for _, encoded in group:
            stream.extend(encoded)
    packed = bytearray(target[:limit]) + stream[::-1]
    padding = -len(packed) % 4
    packed.extend(b"\xff" * padding)
    total = len(packed) + 8
    packed.extend(struct.pack("<II", ((8+padding)<<24) | (total-limit), len(target)-total))
    assert decode(packed) == target
    # The DS expands the stream in place; prove unread input survives every write.
    inplace = packed + bytearray(len(target)-len(packed))
    src, dst = total-8-padding, len(target)
    while src > limit:
        src -= 1
        flags = inplace[src]
        for bit in range(7, -1, -1):
            if dst == limit:
                break
            src -= 1
            b = inplace[src]
            if flags & (1 << bit):
                src -= 1
                distance = ((b & 15)<<8) + inplace[src] + 3
                for _ in range((b>>4)+3):
                    dst -= 1
                    assert dst >= src
                    inplace[dst] = inplace[dst+distance]
            else:
                dst -= 1
                assert dst >= src
                inplace[dst] = b
    assert dst == src == limit and inplace == target
    return packed


HOOK=0x02268B96
SKIP=0x0223E6DC
HELPER=0x0223E6E0
END=0x0223E76A
COPY=0x020D47B8

def bl(a,b,exchange=False):
    delta=b-(a+4 if not exchange else ((a+4)&~3))
    assert delta%2==0 and -0x400000<=delta<0x400000
    return struct.pack('<HH',0xf000|((delta>>12)&0x7ff),(0xe800 if exchange else 0xf800)|((delta>>1)&0x7ff))

def helper_bytes():
    buf=bytearray()
    literals=[]
    branches=[]
    labels={}
    def pc():return HELPER+len(buf)
    def h(*words):buf.extend(struct.pack('<'+'H'*len(words),*words))
    def ldr(reg,value):
        literals.append((pc(),reg,value));h(0)
    def jump(label,cond):
        branches.append((pc(),label,cond));h(0)
    def invoke(dst,exchange=False):buf.extend(bl(pc(),dst,exchange))
    h(0xb510)                         # Keep callee alignment; r4 is the move slot.
    invoke(COPY,True)                  # Original type-icon VRAM copy.
    h(0x9803,0x0061,0x5a40,0x2101)    # move ID from caller's [sp,#4], class attr.
    invoke(0x02073314)
    h(0x2802);jump('done',8)
    h(0x1c03)                         # r3 = category
    ldr(2,20029)
    h(0x18a2,0x6172,0xb40c)          # r2 += slot, template char ID, stack tag.
    h(0x9807,0x9906,0x2202)          # renderer, manager, subscreen.
    invoke(0x02077834)
    h(0xbc0c,0x2800);jump('done',0)   # Restore category r3, skip if load failed.
    h(0x1c18)
    invoke(0x02077818)                # Native palette index for this category.
    h(0x60f0,0x8830,0x3020,0x8030,0x8870,0x3822,0x8070)
    h(0x9805,0x9904,0x1c32,0x2311,0x041b) # template and FX32 screen offset 272.
    invoke(0x0200d740)
    h(0x2800);jump('free',0)
    h(0x00a1,0x1869)
    ldr(2,0x618)
    h(0x5088)                        # categorySprites[slot] = sprite
    jump('done',None)
    labels['free']=pc()
    h(0x9804,0x6971)
    invoke(0x02077868)
    labels['done']=pc()
    h(0xbd10)
    if pc()%4:h(0)
    for where,reg,value in literals:
        disp=(pc()-((where+4)&~3))//4
        assert 0<=disp<256
        struct.pack_into('<H',buf,where-HELPER,0x4800|reg<<8|disp)
        buf.extend(struct.pack('<I',value))
    for where,label,cond in branches:
        struct.pack_into('<H',buf,where-HELPER,branch(where,labels[label],cond))
    assert pc()<=END,hex(pc())
    return buf

def replace_overlay(rom, edit):
    entry, fat_entry, start, end = read_overlay(rom)
    change = edit(decode(rom[start:end]))
    packed = repack(rom[start:end], change)
    new_end = start + len(packed)
    next_start = struct.unpack_from("<I", rom, fat_entry + 8)[0]
    assert new_end <= next_start and all(byte == 255 for byte in rom[end:new_end])
    rom[start:new_end] = packed
    if new_end < end:
        rom[new_end:end] = b"\xff" * (end - new_end)
    struct.pack_into("<I", rom, fat_entry + 4, new_end)
    struct.pack_into("<I", rom, entry + 28, (1 << 24) | len(packed))


def add_icons(overlay):
    assert overlay[SKIP-BASE:SKIP+4-BASE] == bytes.fromhex("00200190")
    assert overlay[HOOK-BASE:HOOK+4-BASE] == bl(HOOK, COPY, True)
    # The replacement EXP formula no longer reads the two counters in this loop.
    # Skip the loop while preserving battle eligibility and base yield calculation.
    struct.pack_into("<H", overlay, SKIP-BASE, branch(SKIP, END))
    code = helper_bytes()
    overlay[HELPER-BASE:HELPER-BASE + len(code)] = code
    overlay[HOOK-BASE:HOOK+4-BASE] = bl(HOOK, HELPER)
    return overlay


def patch_battle(rom):
    replace_overlay(rom, apply_edits)
    replace_overlay(rom, add_icons)
