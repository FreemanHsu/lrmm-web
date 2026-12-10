
var/t1490/stage2-analysis.pe:	file format coff-i386

Disassembly of section .window:

21158014 <.window>:
21159651: 89 e8                        	movl	%ebp, %eax
21159653: 89 e2                        	movl	%esp, %edx
21159655: 60                           	pushal
21159656: e8 00 00 00 00               	calll	0x2115965b <.window+0x1647>
2115965b: 5d                           	popl	%ebp
2115965c: 81 ed 47 16 06 11            	subl	$0x11061647, %ebp       # imm = 0x11061647
21159662: 89 95 49 0f 06 11            	movl	%edx, 0x11060f49(%ebp)
21159668: 89 b5 bd 09 06 11            	movl	%esi, 0x110609bd(%ebp)
2115966e: 89 85 1d 0f 06 11            	movl	%eax, 0x11060f1d(%ebp)
21159674: 89 9d 71 11 06 11            	movl	%ebx, 0x11061171(%ebp)
2115967a: 89 bd 69 0e 06 11            	movl	%edi, 0x11060e69(%ebp)
21159680: b8 01 00 00 00               	movl	$0x1, %eax
21159685: 85 c0                        	testl	%eax, %eax
21159687: 74 0d                        	je	0x21159696 <.window+0x1682>
21159689: 8b 44 24 2c                  	movl	0x2c(%esp), %eax
2115968d: 83 85 49 0f 06 11 08         	addl	$0x8, 0x11060f49(%ebp)
21159694: eb 04                        	jmp	0x2115969a <.window+0x1686>
21159696: 8b 44 24 24                  	movl	0x24(%esp), %eax
2115969a: 89 85 31 15 06 11            	movl	%eax, 0x11061531(%ebp)
211596a0: 83 bd 9d 15 06 11 00         	cmpl	$0x0, 0x1106159d(%ebp)
211596a7: 74 0c                        	je	0x211596b5 <.window+0x16a1>
211596a9: 89 c5                        	movl	%eax, %ebp
211596ab: 89 d4                        	movl	%edx, %esp
211596ad: b8 01 00 00 00               	movl	$0x1, %eax
211596b2: c2 0c 00                     	retl	$0xc
211596b5: 6a 45                        	pushl	$0x45
211596b7: e8 a3 00 00 00               	calll	0x2115975f <.window+0x174b>
211596bc: 68 9a 74 83 07               	pushl	$0x783749a              # imm = 0x783749A
211596c1: e8 df 00 00 00               	calll	0x211597a5 <.window+0x1791>
211596c6: 68 25 4b 89 0a               	pushl	$0xa894b25              # imm = 0xA894B25
211596cb: e8 d5 00 00 00               	calll	0x211597a5 <.window+0x1791>
211596d0: e9 4b 01 00 00               	jmp	0x21159820 <.window+0x180c>
		...
2115975d: 00 00                        	addb	%al, (%eax)
2115975f: 55                           	pushl	%ebp
21159760: 89 e5                        	movl	%esp, %ebp
21159762: 83 ec 28                     	subl	$0x28, %esp
21159765: 60                           	pushal
21159766: e8 00 00 00 00               	calll	0x2115976b <.window+0x1757>
2115976b: 5a                           	popl	%edx
2115976c: 81 ea 57 17 06 11            	subl	$0x11061757, %edx       # imm = 0x11061757
21159772: 89 d3                        	movl	%edx, %ebx
21159774: c7 45 fc 00 00 00 00         	movl	$0x0, -0x4(%ebp)
2115977b: 8b 45 fc                     	movl	-0x4(%ebp), %eax
2115977e: 40                           	incl	%eax
2115977f: 89 45 fc                     	movl	%eax, -0x4(%ebp)
21159782: 81 7d fc 80 00 00 00         	cmpl	$0x80, -0x4(%ebp)
21159789: 74 0f                        	je	0x2115979a <.window+0x1786>
2115978b: 8b 45 08                     	movl	0x8(%ebp), %eax
2115978e: 89 83 c1 16 06 11            	movl	%eax, 0x110616c1(%ebx)
21159794: ff 45 08                     	incl	0x8(%ebp)
21159797: 43                           	incl	%ebx
21159798: eb e1                        	jmp	0x2115977b <.window+0x1767>
2115979a: 89 45 f8                     	movl	%eax, -0x8(%ebp)
2115979d: 61                           	popal
2115979e: 8b 45 f8                     	movl	-0x8(%ebp), %eax
211597a1: c9                           	leave
211597a2: c2 04 00                     	retl	$0x4
211597a5: 55                           	pushl	%ebp
211597a6: 89 e5                        	movl	%esp, %ebp
211597a8: 81 ec 84 00 00 00            	subl	$0x84, %esp
211597ae: 60                           	pushal
211597af: e8 00 00 00 00               	calll	0x211597b4 <.window+0x17a0>
211597b4: 5a                           	popl	%edx
211597b5: 81 ea a0 17 06 11            	subl	$0x110617a0, %edx       # imm = 0x110617A0
211597bb: 8d 85 7c ff ff ff            	leal	-0x84(%ebp), %eax
211597c1: 8b 5d 08                     	movl	0x8(%ebp), %ebx
211597c4: c7 45 fc 00 00 00 00         	movl	$0x0, -0x4(%ebp)
211597cb: 8b 4d fc                     	movl	-0x4(%ebp), %ecx
211597ce: d1 c3                        	roll	%ebx
211597d0: 88 18                        	movb	%bl, (%eax)
211597d2: 41                           	incl	%ecx
211597d3: 89 4d fc                     	movl	%ecx, -0x4(%ebp)
211597d6: 81 7d fc 80 00 00 00         	cmpl	$0x80, -0x4(%ebp)
211597dd: 75 ec                        	jne	0x211597cb <.window+0x17b7>
211597df: c7 45 fc 00 00 00 00         	movl	$0x0, -0x4(%ebp)
211597e6: 8d ba c1 16 06 11            	leal	0x110616c1(%edx), %edi
211597ec: 8d b5 7c ff ff ff            	leal	-0x84(%ebp), %esi
211597f2: 8a 0e                        	movb	(%esi), %cl
211597f4: bb f4 01 00 00               	movl	$0x1f4, %ebx            # imm = 0x1F4
211597f9: b8 ab 37 54 78               	movl	$0x785437ab, %eax       # imm = 0x785437AB
211597fe: d3 d0                        	rcll	%cl, %eax
21159800: 8a 0f                        	movb	(%edi), %cl
21159802: d3 d0                        	rcll	%cl, %eax
21159804: 4b                           	decl	%ebx
21159805: 75 f7                        	jne	0x211597fe <.window+0x17ea>
21159807: 0f af c3                     	imull	%ebx, %eax
2115980a: 47                           	incl	%edi
2115980b: 46                           	incl	%esi
2115980c: 8b 4d fc                     	movl	-0x4(%ebp), %ecx
2115980f: 41                           	incl	%ecx
21159810: 89 4d fc                     	movl	%ecx, -0x4(%ebp)
21159813: 81 f9 80 00 00 00            	cmpl	$0x80, %ecx
21159819: 75 d7                        	jne	0x211597f2 <.window+0x17de>
2115981b: 61                           	popal
2115981c: c9                           	leave
2115981d: c2 04 00                     	retl	$0x4
21159820: b9 00 70 00 00               	movl	$0x7000, %ecx           # imm = 0x7000
21159825: 8d bd 1d 18 06 11            	leal	0x1106181d(%ebp), %edi
2115982b: fe 0f                        	decb	(%edi)
2115982d: 47                           	incl	%edi
2115982e: 49                           	decl	%ecx
2115982f: 75 fa                        	jne	0x2115982b <.window+0x1817>
21159831: b9 22 22 6a 49               	movl	$0x496a2222, %ecx       # imm = 0x496A2222
21159836: bb 01 81 06 f1               	movl	$0xf1068101, %ebx       # imm = 0xF1068101
2115983b: 82 eb 01                     	subb	$0x1, %bl
2115983e: 01 01                        	addl	%eax, (%ecx)
21159840: f1                           	<unknown>
21159841: 8e 86 7c 1a 07 12            	movw	0x12071a7c(%esi), %es
21159847: 51                           	pushl	%ecx
21159848: 65 00 36                     	addb	%dh, %gs:(%esi)
2115984b: 01 01                        	addl	%eax, (%ecx)
2115984d: 01 01                        	addl	%eax, (%ecx)
2115984f: 65 8a 26                     	movb	%gs:(%esi), %ah
21159852: 01 01                        	addl	%eax, (%ecx)
21159854: 01 01                        	addl	%eax, (%ecx)
21159856: e9 01 01 01 01               	jmp	0x2216995c <.window+0x1011948>
2115985b: 59                           	popl	%ecx
2115985c: 8b f9                        	movl	%ecx, %edi
2115985e: e9 0f 01 01 01               	jmp	0x22169972 <.window+0x101195e>
21159863: 7b 92                        	jnp	0x211597f7 <.window+0x17e3>
21159865: e7 4e                        	outl	%eax, $0x4e
21159867: 01 b8 08 99 82 d5            	addl	%edi, -0x2a7d66f8(%eax)
2115986d: dd 09                        	fisttpll	(%ecx)
2115986f: 8a 47 ea                     	movb	-0x16(%edi), %al
21159872: 10 01                        	adcb	%al, (%ecx)
21159874: 01 01                        	addl	%eax, (%ecx)
21159876: 58                           	popl	%eax
21159877: a7                           	cmpsl	%es:(%edi), (%esi)
21159878: b8 07 d5 f1 2f               	movl	$0x2ff1d507, %eax       # imm = 0x2FF1D507
2115987d: 04 bb                        	addb	$-0x45, %al
2115987f: 2e 01 cd                     	addl	%ecx, %ebp
21159882: f6 55 c0                     	notb	-0x40(%ebp)
21159885: 5c                           	popl	%esp
21159886: 2a d1                        	subb	%cl, %dl
21159888: 8c e0                        	movl	%fs, %eax
2115988a: 26 01 f1                     	addl	%esi, %ecx
2115988d: 00 00                        	addb	%al, (%eax)
2115988f: f6 67 bc                     	mulb	-0x44(%edi)
21159892: b5 45                        	movb	$0x45, %ch
21159894: 8a d2                        	movb	%dl, %dl
21159896: 32 00                        	xorb	(%eax), %al
21159898: 67 82 39 4e                  	cmpb	$0x4e, (%bx,%di)
2115989c: 5b                           	popl	%ebx
2115989d: 76 0f                        	jbe	0x211598ae <.window+0x189a>
2115989f: 10 b8 51 3d 02 c3            	adcb	%bh, -0x3cfdc2af(%eax)
211598a5: 82 3b 51                     	cmpb	$0x51, (%ebx)
211598a8: 46                           	incl	%esi
211598a9: 01 01                        	addl	%eax, (%ecx)
211598ab: 75 09                        	jne	0x211598b6 <.window+0x18a2>
211598ad: 2e 01 11                     	addl	%edx, %cs:(%ecx)
211598b0: 01 01                        	addl	%eax, (%ecx)
211598b2: 48                           	decl	%eax
211598b3: ec                           	inb	%dx, %al
211598b4: e4 65                        	inb	$0x65, %al
211598b6: 90                           	nop
211598b7: 06                           	pushl	%es
211598b8: 01 01                        	addl	%eax, (%ecx)
211598ba: 01 01                        	addl	%eax, (%ecx)
211598bc: 84 c5                        	testb	%al, %ch
211598be: 05 8e 96 8f 1a               	addl	$0x1a8f968e, %eax       # imm = 0x1A8F968E
211598c3: 07                           	popl	%es
211598c4: 12 53 65                     	adcb	0x65(%ebx), %dl
211598c7: 00 36                        	addb	%dh, (%esi)
211598c9: 01 01                        	addl	%eax, (%ecx)
211598cb: 01 01                        	addl	%eax, (%ecx)
211598cd: 65 8a 26                     	movb	%gs:(%esi), %ah
211598d0: 01 01                        	addl	%eax, (%ecx)
211598d2: 01 01                        	addl	%eax, (%ecx)
211598d4: 8a c3                        	movb	%bl, %al
211598d6: 02 c9                        	addb	%cl, %cl
211598d8: 2e 01 11                     	addl	%edx, %cs:(%ecx)
211598db: 01 01                        	addl	%eax, (%ecx)
211598dd: bf 02 01 01 01               	movl	$0x1010102, %edi        # imm = 0x1010102
211598e2: 86 f7                        	xchgb	%bh, %dh
211598e4: 75 2d                        	jne	0x21159913 <.window+0x18ff>
211598e6: bf 6e 71 06 01               	movl	$0x106716e, %edi        # imm = 0x106716E
211598eb: 86 f7                        	xchgb	%bh, %dh
211598ed: 76 0c                        	jbe	0x211598fb <.window+0x18e7>
211598ef: 8c 73 3d                     	<unknown>
211598f2: 02 d7                        	addb	%bh, %dl
211598f4: 8c b7 81 01 01 01            	<unknown>
211598fa: 02 d7                        	addb	%bh, %dl
211598fc: 8c 77 11                     	<unknown>
211598ff: 02 d7                        	addb	%bh, %dl
21159901: 8a f2                        	movb	%dl, %dh
21159903: 84 c2                        	testb	%al, %dl
21159905: 09 8a 8e 06 17 07            	orl	%ecx, 0x717068e(%edx)
2115990b: 12 8c 37 8a f2 ec 0d         	adcb	0xdecf28a(%edi,%esi), %cl
21159912: 8e 71 0d                     	<unknown>
21159915: 8a b6 06 17 07 12            	movb	0x12071706(%esi), %dh
2115991b: 8c 71 05                     	<unknown>
2115991e: 82 e7 01                     	andb	$0x1, %bh
21159921: 01 00                        	addl	%eax, (%eax)
21159923: 00 82 ff 01 01 01            	addb	%al, 0x10101ff(%edx)
21159929: 81 77 32 bf 02 01 01         	xorl	$0x10102bf, 0x32(%edi)  # imm = 0x10102BF
21159930: 01 86 f7 75 26 8a            	addl	%eax, -0x75d98a09(%esi)
21159936: cf                           	iretl
21159937: 82 ff 01                     	cmpb	$0x1, %bh
2115993a: 01 f1                        	addl	%esi, %ecx
2115993c: c0 73 11                     	<unknown>
2115993f: 82 ff 01                     	cmpb	$0x1, %bh
21159942: 01 00                        	addl	%eax, (%eax)
21159944: c0 78 09 82                  	sarb	$0x82, 0x9(%eax)
21159948: e7 01                        	outl	%eax, $0x1
2115994a: 01 00                        	addl	%eax, (%eax)
2115994c: 00 ec                        	addb	%ch, %ah
2115994e: 0a 8c 77 02 82 e7 01         	orb	0x1e78202(%edi,%esi,2), %cl
21159955: 01 00                        	addl	%eax, (%eax)
21159957: 00 ec                        	addb	%ch, %ah
21159959: 04 8c                        	addb	$-0x74, %al
2115995b: 71 1d                        	jno	0x2115997a <.window+0x1966>
2115995d: 32 c1                        	xorb	%cl, %al
2115995f: 84 f9                        	testb	%bh, %cl
21159961: 33 75 20                     	xorl	0x20(%ebp), %esi
21159964: 67 82 3f 4e                  	cmpb	$0x4e, (%bx)
21159968: 5b                           	popl	%ebx
21159969: 75 0a                        	jne	0x21159975 <.window+0x1961>
2115996b: 82 ef 01                     	subb	$0x1, %bh
2115996e: 01 02                        	addl	%eax, (%edx)
21159970: 01 41 ec                     	addl	%eax, -0x14(%ecx)
21159973: ec                           	inb	%dx, %al
21159974: 8c 7f 3d                     	<unknown>
21159977: 02 f8                        	addb	%al, %bh
21159979: 82 40 51 46                  	addb	$0x46, 0x51(%eax)
2115997d: 01 01                        	addl	%eax, (%ecx)
2115997f: 75 45                        	jne	0x211599c6 <.window+0x19b2>
21159981: ec                           	inb	%dx, %al
21159982: e9 65 90 06 01               	jmp	0x221c29ec <.window+0x106a9d8>
21159987: 01 01                        	addl	%eax, (%ecx)
21159989: 01 84 c5 05 62 c4 52         	addl	%eax, 0x52c46205(%ebp,%eax,8)
21159990: 8c 4d 25                     	movw	%cs, 0x25(%ebp)
21159993: 11 82 aa b1 01 01            	adcl	%eax, 0x101b1aa(%edx)
21159999: 01 01                        	addl	%eax, (%ecx)
2115999b: 11 01                        	adcl	%eax, (%ecx)
2115999d: 01 5a 32                     	addl	%ebx, 0x32(%edx)
211599a0: c1 c4 52                     	roll	$0x52, %esp
211599a3: 8c 4d 25                     	movw	%cs, 0x25(%ebp)
211599a6: 11 56 e9                     	adcl	%edx, -0x17(%esi)
211599a9: 01 01                        	addl	%eax, (%ecx)
211599ab: 01 01                        	addl	%eax, (%ecx)
211599ad: 5e                           	popl	%esi
211599ae: 82 ee 9a                     	subb	$-0x66, %dh
211599b1: 1a 07                        	sbbb	(%edi), %al
211599b3: 12 8e 86 58 1a 07            	adcb	0x71a5886(%esi), %cl
211599b9: 12 8a 82 b9 01 01            	adcb	0x101b982(%edx), %cl
211599bf: 01 5e 5a                     	addl	%ebx, 0x5a(%esi)
211599c2: 32 c1                        	xorb	%cl, %al
211599c4: c4 97 65 90 06 01            	lesl	0x1069065(%edi), %edx
211599ca: 01 01                        	addl	%eax, (%ecx)
211599cc: 01 84 c5 05 61 10 b8         	addl	%eax, -0x47ef9efb(%ebp,%eax,8)
211599d3: d0 10                        	rclb	(%eax)
211599d5: 81 12 01 01 01 ea            	adcl	$0xea010101, (%edx)     # imm = 0xEA010101
211599db: 0d 01 01 01 30               	orl	$0x30010101, %eax       # imm = 0x30010101
211599e0: a4                           	movsb	(%esi), %es:(%edi)
211599e1: 53                           	pushl	%ebx
211599e2: 90                           	nop
211599e3: 1d 91 4b f0 d5               	sbbl	$0xd5f04b91, %eax       # imm = 0xD5F04B91
211599e8: 58                           	popl	%eax
211599e9: a7                           	cmpsl	%es:(%edi), (%esi)
211599ea: fd                           	std
211599eb: 62 10                        	bound	%edx, (%eax)
211599ed: 89 03                        	movl	%eax, (%ebx)
211599ef: 01 01                        	addl	%eax, (%ecx)
211599f1: 01 8c df 67 8d da ea         	addl	%ecx, -0x15257299(%edi,%ebx,8)
211599f8: 09 01                        	orl	%eax, (%ecx)
211599fa: 01 01                        	addl	%eax, (%ecx)
211599fc: 33 d1                        	xorl	%ecx, %edx
211599fe: 84 db                        	testb	%bl, %bl
