"""EasyFlash cartridge of the NewMenu-r4 version: PAL and NTSC on one cartridge.

python tools/build_easyflash.py      (after TrainerMenu/build_newmenu.py; needs EasyFlashKit)

All files are those of the r4 disks (Build/Guide/Krill-PAL, Krill-NTSC), packed with Dali.
Krill's loader is replaced at its three places (Source/easyflash); menu and guide do not speak
of disks. The names of the PAL files start with F as on the disk, those of the NTSC files with G.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
KIT = Path(os.environ.get('EASYFLASH_KIT', ROOT.parent/'EasyFlashKit'))
OUT = ROOT/'Build/EasyFlash'
SRC = ROOT/'Source/easyflash'
MENU = ROOT/'TrainerMenu'
ACME = Path(r'C:\C64\Tools\Assembler\acme0.95.6win\acme\acme.exe')
CRT = ROOT/'Dist/FlimbosQuest-Ultimate-NewMenu-r4-EasyFlash.crt'
FIRST = dict(pal=70, ntsc=71)


def load_kit():
    spec = importlib.util.spec_from_file_location('easyflash', KIT/'tools/easyflash.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def change(text, *pairs):
    for old, new in pairs:
        assert text.count(old) == 1, (text.count(old), old)
        text = text.replace(old, new)
    return text


def run(command, cwd=ROOT):
    r = subprocess.run([str(a) for a in command], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout+r.stderr


def frontend(ef):
    """Menu and guide (file 15), the same for PAL and NTSC."""
    menu = json.loads((MENU/'flimbo_menu_wordkey.json').read_text())
    menu['title'][1] = 'ULTIMATE R4 EASYFLASH - TRAINERS'
    (OUT/'menu.json').write_text(json.dumps(menu, indent=1))
    run([sys.executable, ROOT.parent/'TrainerMenuKit/tools/build_menu.py', OUT/'menu.json', OUT/'kit'])
    (OUT/'game-docs.asm').write_text(change((MENU/'game-docs.asm').read_text(),
        ('Line("Choose the PAL or NTSC disk for the C64.")', 'Line("The cartridge holds the PAL and the NTSC")'),
        ('Line("Load its first file, then RUN.")', 'Line("game and starts the one for your C64.")'),
        ('Line("Hold SPACE on RUN for KERNAL loading.")', 'Line("No disk drive is needed.")')))
    (OUT/'frontend.asm').write_text((MENU/'frontend.asm').read_text())
    data, names = ef.assemble(OUT/'frontend.asm', OUT/'frontend.bin', [OUT, OUT/'kit'])
    assert names['trainer_options'] == 0x2003 and names['trainer_master'] == 0x200a and data[0] == 0x4c
    (OUT/'frontend-labels.txt').write_text(''.join('%s = $%04x\n' % r for r in sorted(names.items())))
    return data


def boot(video, folder, core, story):
    """START of the disk with the loaders of the cartridge: shadow image and boot code."""
    build = ROOT/('Build/Guide/Krill-'+video.upper())
    shadow = bytearray((build/'shadow-image.bin').read_bytes())
    assert len(shadow) == 0xd00 and len(core) == 0x380 and len(story) == 0x400
    shadow[:0x380], shadow[0x600:0xa00] = core, story
    for start, end, name in ((0x400, 0x600, b'FA\0'), (0xc00, 0xd00, b'FN\0')):
        assert shadow[start:end].count(name) == 1
        shadow[start+shadow[start:end].index(name)] = FIRST[video]
    (folder/'shadow-image.bin').write_bytes(shadow)
    (folder/'early-labels.inc').write_text((build/'early-labels.inc').read_text())
    text = (ROOT/'Source/krill-boot.asm').read_text().replace('Build/KrillGame/', folder.relative_to(ROOT).as_posix()+'/')
    a, b = text.index('select_io\n'), text.index('failed\n')
    text = text[:a]+'        lda #0\n        tax\n        jmp installed\n'+text[b:]
    text = change(text, ('!bin "Build/KrillPrimary/install-c64.prg",,2\n', ''))
    (folder/'boot.asm').write_text(text)
    run([ACME, '-f', 'cbm', '-o', folder/'boot.prg', '--labeldump', folder/'boot-labels.txt', folder/'boot.asm'])
    data = (folder/'boot.prg').read_bytes()
    assert data[:2] == b'\x01\x08'
    return data[2:]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ef = load_kit()
    menu = frontend(ef)
    cart = ef.Cartridge("FLIMBO'S QUEST", OUT/'cart', namep=0x6d, destp=0x6f, lz=0x71, chunk=16, work=0x7000)
    cart.raw(b'BOOT', 0xc000, bytes(0x200))
    builds = {}
    for video in ('pal', 'ntsc'):
        folder = OUT/video
        folder.mkdir(exist_ok=True)
        (folder/'region.asm').write_text('.const FIRST = %d\n' % FIRST[video])
        builds[video] = json.loads((ROOT/('Build/Guide/Krill-%s/manifest.json' % video.upper())).read_text())['files']
        cart.raw(b'S'+video[:1].upper().encode(), 0x0801, bytes(0x3100))
        for row in builds[video]:
            if row['index'] not in (22, 24):                # KERNAL fallback: not needed
                cart.raw(bytes([FIRST[video], 65+row['index']]), 0x0801, b'?')
    libs = cart.config()
    plan, cart.files = [f['name'] for f in cart.files], []
    asm = lambda name, *more: ef.assemble(SRC/(name+'.asm'), OUT/(name+'.bin'), [*more, *libs])[0]
    core, story = asm('loader-menu'), asm('loader-story')
    cart.raw(b'BOOT', 0xc000, asm('boot'))
    for video in ('pal', 'ntsc'):
        folder, build = OUT/video, ROOT/('Build/Guide/Krill-'+video.upper())
        cart.packed(b'S'+video[:1].upper().encode(), 0x0801, boot(video, folder, core, story))
        for row in builds[video]:
            i = row['index']
            if i in (22, 24):
                continue
            prg = (build/row['source']).read_bytes()
            dest, data = prg[0] | prg[1] << 8, prg[2:]
            if i == 15:
                dest, data = 0x2000, menu
            elif i == 21:
                assert dest == 0x7660 and len(data) == 0x219
                data = asm('driver-game', folder)
                assert len(data) == 0x219
            elif i == 23:
                assert data.count(b'FA\0') == 1
                data = data.replace(b'FA\0', bytes([FIRST[video]])+b'A\0')
            name = bytes([FIRST[video], 65+i])
            (cart.packed if row['packing'] == 'dali' else cart.raw)(name, dest, data)
            f = cart.files[-1]
            assert f['load']+len(f['data']) <= dest+len(data), name      # nothing behind the file is touched
    assert [f['name'] for f in cart.files] == plan
    for video in ('pal', 'ntsc'):                           # a build folder for the qualification scripts
        folder, build = OUT/('Krill-'+video.upper()), ROOT/('Build/Guide/Krill-'+video.upper())
        folder.mkdir(exist_ok=True)
        for p in [*build.glob('*.prg'), *build.glob('*-labels.*'), build/'manifest.json']:
            shutil.copyfile(p, folder/p.name)
        (folder/'native-driver.prg').write_bytes(b'\x60\x76'+asm('driver-game', OUT/video))
        (folder/'frontend.prg').write_bytes(b'\0\x20'+menu)
        shutil.copyfile(OUT/video/'boot-labels.txt', folder/'boot-labels.txt')
        shutil.copyfile(OUT/'frontend-labels.txt', OUT/video/'frontend-labels.txt')
    info = cart.write(CRT, b'BOOT', 0xc000)
    info['crt'] = CRT.relative_to(ROOT).as_posix()
    info['names'] = [f['name'].decode() for f in cart.files]
    (OUT/'manifest.json').write_text(json.dumps(info, indent=1)+'\n')
    print(json.dumps({k: v for k, v in info.items() if k != 'names'}, indent=1))


if __name__ == '__main__':
    main()
