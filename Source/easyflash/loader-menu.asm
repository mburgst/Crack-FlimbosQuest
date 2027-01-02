// EasyFlash: takes the place of Krill's loader at $c800 (menu, title and first game load).
// Same calls: $c800 and $c814, X/Y = name; raw and packed files need no difference here.
#import "ef-resident.asm"
* = $c800
    clc
    bcc EfLoad
.fill $c814-*, 0
    clc
    EfLoader()
.errorif * > $cb80, "loader reaches the IRQ bridge"
.fill $cb80-*, 0
