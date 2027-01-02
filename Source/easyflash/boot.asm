// EasyFlash: first program. Starts the PAL or the NTSC version, whichever fits the computer.
#import "ef-resident.asm"
* = $c000
start:
    sei
    lda #$0b
    sta $d011
    lda #0
    sta $d020
    sta $d021
    sta last
!:  bit $d011                           // highest line number: PAL $137, NTSC $106
    bpl !-
!:  lda $d012
    cmp last
    bcc !+
    sta last
!:  bit $d011
    bmi !--
    lda last
    cmp #$20
    lda #'P'
    bcs !+
    lda #'N'
!:  sta name+1
    ldx #<name
    ldy #>name
    clc
    jsr EfLoad
    bcs failed
    jmp $080d
failed:
    inc $d020
    jmp failed
last:
    .byte 0
.encoding "petscii_upper"
name:
    .text "S?"
    .byte 0
    EfLoader()
.errorif * > $c800, "boot too long"
