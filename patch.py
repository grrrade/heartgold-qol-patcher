#!/usr/bin/env python3
"""Generate a HeartGold QoL build from local, version-checked inputs."""

import argparse
import hashlib
from pathlib import Path
import sys
from zipfile import BadZipFile

from battle import patch_battle
from evolutions import patch_evolutions
from translation import patch_translation


USA_SHA256 = "65f02a56842b75aa92d775d56d657a56fe3fa993550b04dc20704ab82d760105"
USA_SIZE = 128 * 1024 * 1024


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="ROM HeartGold USA original")
    parser.add_argument("-o", "--output", type=Path, help="Caminho para criar a nova ROM")
    parser.add_argument("--pt-br", metavar="ZIP", type=Path, help="ZIP de 2016 do PTP (opcional)")
    args = parser.parse_args()
    output = args.output or Path("HeartGold QoL - PT-BR.nds" if args.pt_br else "HeartGold QoL.nds")
    if sys.flags.optimize:
        parser.error("Execute com python sem -O para manter as verificações do patch.")
    if output.suffix.lower() != ".nds":
        parser.error("A saída deve ter a extensão .nds.")
    try:
        if output.exists():
            raise ValueError(f"A saída já existe: {output}")
        if args.rom.stat().st_size != USA_SIZE:
            raise ValueError("Tamanho incorreto. Use a ROM original HeartGold USA de 128 MiB.")
        original = args.rom.read_bytes()
        if hashlib.sha256(original).hexdigest() != USA_SHA256:
            raise ValueError(f"ROM incompatível. O SHA-256 esperado é {USA_SHA256}.")
        result = bytearray(original)
        patch_battle(result)
        patch_evolutions(result)
        if args.pt_br:
            patch_translation(original, result, args.pt_br)
        digest = hashlib.sha256(result).hexdigest()
        with output.open("xb") as file:
            file.write(result)
    except AssertionError:
        parser.exit(1, "O patch falhou em uma verificação interna. A ROM de entrada foi preservada.\n")
    except (ValueError, OSError, BadZipFile) as error:
        parser.exit(1, f"Erro: {error}\n")
    print(f"Criada: {output.resolve()}\nSHA-256: {digest}")


if __name__ == "__main__":
    main()
