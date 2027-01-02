// EasyFlash: the loader of the running game (Source/krill-native-driver.asm), in the space of
// the original loader. File 24 (temporary wrapper at $ca00) saves the stack and calls $7663.
#import "ef-resident.asm"
#import "region.asm"
* = $7660
    jmp request
    clc                                 // $7663
    EfLoader()
request:
    stx resource+1
    ldx #<wrapper
    ldy #>wrapper
    jsr $7663
resource:
    ldx #0
    jmp $ca00
wrapper:
    .byte FIRST, 88, 0
.errorif * > $786f, "driver too long"
.fill $786f-*, 0
    bit $32                             // sound effects gate
    bmi held
    jmp $5104
held:
    rts
.fill $7879-*, 0
