"""Read files and archive entries from the supported Nintendo DS image."""

import struct


def file_span(rom, path):
    fnt, fnt_size, fat, fat_size = struct.unpack_from("<4I", rom, 0x40)
    directory = 0
    parts = path.split("/")
    for depth, part in enumerate(parts):
        offset, file_id, _ = struct.unpack_from("<IHH", rom, fnt + 8 * directory)
        cursor = fnt + offset
        while cursor < fnt + fnt_size and (length := rom[cursor]):
            cursor += 1
            end = cursor + (length & 127)
            name = rom[cursor:end].decode("ascii")
            cursor = end
            if length & 128:
                subdirectory, = struct.unpack_from("<H", rom, cursor)
                cursor += 2
                if name == part and depth < len(parts) - 1:
                    directory = subdirectory - 0xF000
                    break
            else:
                if name == part and depth == len(parts) - 1:
                    assert file_id * 8 < fat_size
                    return struct.unpack_from("<II", rom, fat + file_id * 8)
                file_id += 1
        else:
            raise ValueError(f"Arquivo interno ausente: {path}")
    raise ValueError(f"Caminho interno inválido: {path}")


def narc_members(data, start, end):
    assert data[start:start + 4] == b"NARC"
    assert struct.unpack_from("<I", data, start + 8)[0] == end - start
    header_size, count = struct.unpack_from("<HH", data, start + 12)
    chunks = {}
    cursor = start + header_size
    for _ in range(count):
        tag, size = struct.unpack_from("<4sI", data, cursor)
        chunks[tag] = (cursor + 8, size - 8)
        cursor += size
    assert cursor == end
    table, table_size = chunks[b"BTAF"]
    payload, capacity = chunks[b"GMIF"]
    member_count, = struct.unpack_from("<I", data, table)
    assert table_size == 4 + 8 * member_count
    members = []
    for slot in range(member_count):
        first, last = struct.unpack_from("<II", data, table + 4 + slot * 8)
        assert 0 <= first <= last <= capacity
        members.append((payload + first, payload + last))
    return members
