; Proportional English letters for the kernel's window printer ($7BF5). Loaded with the game's length tables into RAM bank
; $6C, which stays mapped at $C000 (disc sector 0x35, unused part of the tables). tools/build.py patches the kernel.
; A window's column ($10, window byte 6) counts pixels instead of 12-pixel cells; Shift-JIS characters still advance by 12.
; Text bytes 20-7F = one letter of `font`; a Shift-JIS pair is drawn the game's way.

.MEMORYMAP
DEFAULTSLOT 0
SLOT 0 $D800 $0800
.ENDME
.ROMBANKMAP
BANKSTOTAL 1
BANKSIZE $0800
BANKS 1
.ENDRO
.EMPTYFILL $FF

.BANK 0 SLOT 0
.ORGA $D804
; $7BFE: glyph of the character $0F/$0E -> $3ED0 (12 rows of 2 bytes), its width -> width
fetch:  lda $0F
        bne sjis
        lda $0E
        sec
        sbc #$20
        tay
        lda widths.w,y
        sta width.w
        stz $17
        tya
        asl a
        rol $17
        asl a
        rol $17
        sta $16                 ; 4n
        ldy $17
        asl a
        rol $17                 ; 8n
        clc
        adc $16
        sta $16
        tya
        adc $17                 ; 12n
        sta $17
        lda $16
        clc
        adc #<font
        sta $16
        lda $17
        adc #>font
        sta $17
        cly
        clx
-       lda ($16),y
        sta $3ED0.w,x
        inx
        stz $3ED0.w,x
        inx
        iny
        cpy #12
        bne -
        rts
sjis:   lda #12
        sta width.w
        jmp $7DFD

; $7C31: move past the letter; carry set = the line is full
advance: lda $10
        clc
        adc width.w
        sta $10
        bcs +
        cmp $3EC3.w,x
+       rts

; $7B8F: pixels in a line of Y cells -> $3EC3,x
limit:  tya
        jsr times12
        sta $3EC3.w,x
        rts

; $7C5B: mask of the letter's cell -> A (first 8 pixels), $0A, $0B
mask:   ldy width.w
        stz $0B
        lda masklo.w,y
        sta $0A
        lda maskhi.w,y
        rts

; $7D99: start of a print. A position given by the caller is in cells, the one kept in the window in pixels
start:  lda $08
        sta $10
        lda $09
        sta $11
        jsr $7DDF
        jsr $7D63
        lda $11
        ora $10
        bmi +
        lda $10
        jsr times12
        sta $10
        jmp $7DB8
+       ldy #6
        lda ($16),y
        sta $10
        iny
        lda ($16),y
        sta $11
        jmp $7DB8

; $7993: position for the typed text, cells -> pixels
setpos: jsr $7D7A
        lda $08
        jsr times12
        sta $08
        rts

times12: asl a
        asl a
        sta temp.w
        asl a
        clc
        adc temp.w
        rts

; $78EA: typed text shows one Japanese character or two letters at a time
pace:   ldy #8
        lda ($16),y
        beq +
        lda $0F
        bne stop
        lda half.w
        eor #1
        sta half.w
        bne +
stop:   rts
+       jmp $787F

width:  .db 12
temp:   .db 0
half:   .db 0
maskhi: .db $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF,$FF,$FF,$FF,$FF
masklo: .db $00,$00,$00,$00,$00,$00,$00,$00,$00,$80,$C0,$E0,$F0
code_end:

.ORGA $DB20
widths: .dsb 96, 0
font:   .dsb 1152, 0
