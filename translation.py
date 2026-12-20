"""Import the verified message window of the optional PTP xdelta."""

import hashlib
import struct
import zlib
from zipfile import ZipFile

from nitrofs import file_span, narc_members

MEMBER = "Pokemon HeartGold (BR).xdelta"
MEMBER_SIZE = 2_099_951
MEMBER_SHA256 = "8d563b124581292b34d51bdb9c511d5d6fc5c5b3f6106b3788f5e934f66773db"
WINDOW_SIZE = 0x800000
ENGLISH_BANKS = {220, 222, 223, 224, 750, 751}


class Reader:
    def __init__(self, data):
        self.data = data
        self.cursor = 0

    def take(self, size):
        end = self.cursor + size
        if size < 0 or end > len(self.data):
            raise ValueError("Bloco xdelta truncado.")
        result = self.data[self.cursor:end]
        self.cursor = end
        return result

    def byte(self):
        return self.take(1)[0]

    def integer(self):
        value = 0
        for _ in range(10):
            byte = self.byte()
            value = (value << 7) | (byte & 127)
            if byte < 128:
                return value
        raise ValueError("Inteiro xdelta inválido.")


def instruction_table():
    table = [(("run", 0, 0),)]
    table.extend((("add", size, 0),) for size in range(18))
    for mode in range(9):
        table.extend((("copy", size, mode),) for size in (0, *range(4, 19)))
    for mode in range(9):
        for added in range(1, 5):
            for copied in range(4, 7 if mode < 6 else 5):
                table.append((("add", added, 0), ("copy", copied, mode)))
    table.extend((("copy", 4, mode), ("add", 1, 0)) for mode in range(9))
    assert len(table) == 256
    return table


def decode_window(source, delta):
    assert delta.integer() == WINDOW_SIZE and delta.byte() == 0
    sizes = [delta.integer() for _ in range(3)]
    checksum = int.from_bytes(delta.take(4), "big")
    assert checksum == 0x7AE31D17
    data, instructions, addresses = [Reader(delta.take(size)) for size in sizes]
    assert delta.cursor == len(delta.data)
    table = instruction_table()
    near = [0] * 4
    same = [0] * 768
    next_near = 0
    result = bytearray()
    while instructions.cursor < len(instructions.data):
        for action, size, mode in table[instructions.byte()]:
            length = size or instructions.integer()
            assert length > 0 and len(result) + length <= WINDOW_SIZE
            if action == "add":
                result.extend(data.take(length))
                continue
            if action == "run":
                result.extend(data.take(1) * length)
                continue
            here = len(source) + len(result)
            if mode == 0:
                address = addresses.integer()
            elif mode == 1:
                address = here - addresses.integer()
            elif mode < 6:
                address = near[mode - 2] + addresses.integer()
            else:
                address = same[(mode - 6) * 256 + addresses.byte()]
            assert 0 <= address < here
            near[next_near] = address
            next_near = (next_near + 1) % 4
            same[address % 768] = address
            if address < len(source):
                assert address + length <= len(source)
                result.extend(source[address:address + length])
            else:
                pattern = result[address - len(source):][:length]
                count = (length + len(pattern) - 1) // len(pattern)
                result.extend((pattern * count)[:length])
    assert data.cursor == len(data.data) and addresses.cursor == len(addresses.data)
    if len(result) != WINDOW_SIZE or zlib.adler32(result) != checksum:
        raise ValueError("O bloco de mensagens do PTP falhou na validação Adler-32.")
    return result


def load_messages_window(clean_rom, zip_path):
    with ZipFile(zip_path) as archive:
        members = archive.infolist()
        if len(members) != 1 or members[0].filename != MEMBER or members[0].file_size != MEMBER_SIZE:
            raise ValueError("Este ZIP não corresponde à edição de 2016 do PTP.")
        patch = archive.read(members[0])
    if hashlib.sha256(patch).hexdigest() != MEMBER_SHA256:
        raise ValueError("O xdelta do PTP tem um SHA-256 diferente da versão suportada.")
    reader = Reader(patch)
    assert reader.take(5) == b"\xd6\xc3\xc4\x00\x04"
    reader.take(reader.integer())
    for _ in range(5):
        assert reader.byte() == 5
        source_size = reader.integer()
        source_offset = reader.integer()
        delta = reader.take(reader.integer())
    assert (source_offset, source_size) == (0x2000000, 0x2330630)
    window = memoryview(clean_rom)[source_offset:source_offset + source_size]
    return decode_window(window, Reader(delta))


def ptp_banks(clean_rom, zip_path, start):
    window = load_messages_window(clean_rom, zip_path)
    offset = start - 4 * WINDOW_SIZE
    assert window[offset:offset + 8] == clean_rom[start:start + 8]
    assert window[offset + 16:offset + 20] == b"BTAF"
    fat_size, count = struct.unpack_from("<II", window, offset + 20)
    assert count == 829 and fat_size == 12 + 8 * count
    names = offset + 16 + fat_size
    assert window[names:names + 4] == b"BTNF"
    image = names + struct.unpack_from("<I", window, names + 4)[0]
    assert window[image:image + 4] == b"GMIF"
    # The PTP archive size in the file header is inconsistent. Use its member
    # offsets inside the checksum-verified window, then rebuild the USA archive.
    last = 0
    for bank in range(count):
        a, b = struct.unpack_from("<II", window, offset + 28 + bank * 8)
        assert a == (last + 3) & ~3 and a < b and image + 8 + b <= len(window)
        yield window[image + 8 + a:image + 8 + b]
        last = b
    assert last == 4_603_282


def patch_translation(clean_rom, modified_rom, zip_path):
    start, end = file_span(clean_rom, "a/0/2/7")
    members = narc_members(clean_rom, start, end)
    donor = list(ptp_banks(clean_rom, zip_path, start))
    assert len(donor) == len(members)
    payload = members[0][0]
    modified_rom[payload:end] = bytes(end - payload)
    position = 0
    for i, ((first, last), bank) in enumerate(zip(members, donor)):
        original = clean_rom[first:last]
        assert original[:2] == bank[:2] and len(bank) % 2 == 0
        assert 4 + 8 * int.from_bytes(bank[:2], "little") <= len(bank)
        if i in ENGLISH_BANKS:
            bank = original
        bank_end = position + len(bank)
        assert payload + bank_end <= end
        struct.pack_into("<II", modified_rom, start + 28 + i * 8, position, bank_end)
        modified_rom[payload + position:payload + bank_end] = bank
        position = (bank_end + 3) & ~3
    assert len(narc_members(modified_rom, start, end)) == len(members)
