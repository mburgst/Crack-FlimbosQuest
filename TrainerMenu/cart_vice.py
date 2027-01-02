"""Lets the disk qualifications run from the EasyFlash cartridge: the image goes into the
cartridge port instead of a drive, the computer starts it by itself, and $ba (no device was
used) reads as the device the scripts expect. Everything else stays as on a disk."""
import os
os.environ['FLIMBO_MENU_BUILD'] = 'Build/EasyFlash'
import hidden_vice  # noqa: E402

Base = hidden_vice.HiddenViceBinary


class CartVice(Base):
    def __init__(self, vice, log, machine=None, extra_cli=(), **more):
        cli, rest, image = list(extra_cli), [], None
        while cli:
            a = cli.pop(0)
            if a.startswith('-drive') or a == '+autostart-handle-tde':
                if a.endswith('type'): cli.pop(0)
            elif a in ('-8', '-9', '-10', '-11'):
                image = image or cli.pop(0)
            else:
                rest.append(a)
        super().__init__(vice, log, machine=machine, extra_cli=['-cartcrt', image, '+easyflashcrtwrite', *rest], **more)

    def autostart(self, media, *a, **k): pass
    def key_buffer(self, *a, **k): pass                 # LOAD and RUN

    def resume_until(self, address, *a, **k):           # $a474: BASIC waits for LOAD
        return None if address == 0xa474 else super().resume_until(address, *a, **k)

    def memory(self, start, end, *a, **k):
        return b'\x08' if (start, end) == (0xba, 0xba) else super().memory(start, end, *a, **k)


hidden_vice.HiddenViceBinary = CartVice
