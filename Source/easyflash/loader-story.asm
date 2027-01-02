// EasyFlash: the temporary loader at $0400, used while the story replaces $0800-$cfff.
#import "ef-resident.asm"
* = $0400
.fill $14, 0
    clc                                 // $0414
    EfLoader()
.errorif * > $0800, "story loader too long"
.fill $0800-*, 0
