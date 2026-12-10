
var/t1490/stage1-analysis.pe:	file format coff-i386

Disassembly of section .window:

21269000 <.window>:
21269000: b8 01 00 00 00               	movl	$0x1, %eax
21269005: 60                           	pushal
21269006: 0b c0                        	orl	%eax, %eax
21269008: 74 68                        	je	0x21269072 <.window+0x72>
2126900a: e8 00 00 00 00               	calll	0x2126900f <.window+0xf>
2126900f: 58                           	popl	%eax
21269010: 05 53 00 00 00               	addl	$0x53, %eax
21269015: 80 38 e9                     	cmpb	$-0x17, (%eax)
21269018: 75 13                        	jne	0x2126902d <.window+0x2d>
2126901a: 61                           	popal
2126901b: eb 45                        	jmp	0x21269062 <.window+0x62>
2126901d: db 2d 23 90 26 21            	fldt	0x21269023
21269023: ff ff                        	<unknown>
21269025: ff ff                        	<unknown>
21269027: ff ff                        	<unknown>
21269029: ff ff                        	<unknown>
2126902b: 3d 40 e8 00 00               	cmpl	$0xe840, %eax           # imm = 0xE840
21269030: 00 00                        	addb	%al, (%eax)
21269032: 58                           	popl	%eax
21269033: 25 00 f0 ff ff               	andl	$0xfffff000, %eax       # imm = 0xFFFFF000
21269038: 33 ff                        	xorl	%edi, %edi
2126903a: 66 bb 19 5a                  	movw	$0x5a19, %bx            # imm = 0x5A19
2126903e: 66 83 c3 34                  	addw	$0x34, %bx
21269042: 66 39 18                     	cmpw	%bx, (%eax)
21269045: 75 12                        	jne	0x21269059 <.window+0x59>
21269047: 0f b7 50 3c                  	movzwl	0x3c(%eax), %edx
2126904b: 03 d0                        	addl	%eax, %edx
2126904d: bb e9 44 00 00               	movl	$0x44e9, %ebx           # imm = 0x44E9
21269052: 83 c3 67                     	addl	$0x67, %ebx
21269055: 39 1a                        	cmpl	%ebx, (%edx)
21269057: 74 07                        	je	0x21269060 <.window+0x60>
21269059: 2d 00 10 00 00               	subl	$0x1000, %eax           # imm = 0x1000
2126905e: eb da                        	jmp	0x2126903a <.window+0x3a>
21269060: 8b f8                        	movl	%eax, %edi
21269062: b8 14 80 05 00               	movl	$0x58014, %eax          # imm = 0x58014
21269067: 03 c7                        	addl	%edi, %eax
21269069: b9 22 92 16 00               	movl	$0x169222, %ecx         # imm = 0x169222
2126906e: 03 cf                        	addl	%edi, %ecx
21269070: eb 0a                        	jmp	0x2126907c <.window+0x7c>
21269072: b8 14 80 15 21               	movl	$0x21158014, %eax       # imm = 0x21158014
21269077: b9 22 92 26 21               	movl	$0x21269222, %ecx       # imm = 0x21269222
2126907c: 50                           	pushl	%eax
2126907d: 51                           	pushl	%ecx
2126907e: e8 4c 00 00 00               	calll	0x212690cf <.window+0xcf>
21269083: e8 00 00 00 00               	calll	0x21269088 <.window+0x88>
21269088: 58                           	popl	%eax
21269089: 2d 26 00 00 00               	subl	$0x26, %eax
2126908e: b9 b5 09 08 10               	movl	$0x100809b5, %ecx       # imm = 0x100809B5
21269093: 81 e9 ff 07 08 10            	subl	$0x100807ff, %ecx       # imm = 0x100807FF
21269099: 89 48 01                     	movl	%ecx, 0x1(%eax)
2126909c: c6 00 e9                     	movb	$-0x17, (%eax)
2126909f: 61                           	popal
212690a0: e8 0d 00 00 00               	calll	0x212690b2 <.window+0xb2>
212690a5: 8b 4c 24 0c                  	movl	0xc(%esp), %ecx
212690a9: ff 81 b8 00 00 00            	incl	0xb8(%ecx)
212690af: 33 c0                        	xorl	%eax, %eax
212690b1: c3                           	retl
212690b2: 64 ff 35 00 00 00 00         	pushl	%fs:0x0
212690b9: 64 89 25 00 00 00 00         	movl	%esp, %fs:0x0
212690c0: b8 01 00 00 00               	movl	$0x1, %eax
212690c5: 0b c0                        	orl	%eax, %eax
212690c7: 74 01                        	je	0x212690ca <.window+0xca>
212690c9: fb                           	sti
212690ca: e9 4e 01 00 00               	jmp	0x2126921d <.window+0x21d>
212690cf: 60                           	pushal
212690d0: 8b 74 24 24                  	movl	0x24(%esp), %esi
212690d4: 8b 7c 24 28                  	movl	0x28(%esp), %edi
212690d8: fc                           	cld
212690d9: b2 80                        	movb	$-0x80, %dl
212690db: 8a 06                        	movb	(%esi), %al
212690dd: 46                           	incl	%esi
212690de: 88 07                        	movb	%al, (%edi)
212690e0: 47                           	incl	%edi
212690e1: bb 02 00 00 00               	movl	$0x2, %ebx
212690e6: 02 d2                        	addb	%dl, %dl
212690e8: 75 05                        	jne	0x212690ef <.window+0xef>
212690ea: 8a 16                        	movb	(%esi), %dl
212690ec: 46                           	incl	%esi
212690ed: 12 d2                        	adcb	%dl, %dl
212690ef: 73 ea                        	jae	0x212690db <.window+0xdb>
212690f1: 02 d2                        	addb	%dl, %dl
212690f3: 75 05                        	jne	0x212690fa <.window+0xfa>
212690f5: 8a 16                        	movb	(%esi), %dl
212690f7: 46                           	incl	%esi
212690f8: 12 d2                        	adcb	%dl, %dl
212690fa: 73 4f                        	jae	0x2126914b <.window+0x14b>
212690fc: 33 c0                        	xorl	%eax, %eax
212690fe: 02 d2                        	addb	%dl, %dl
21269100: 75 05                        	jne	0x21269107 <.window+0x107>
21269102: 8a 16                        	movb	(%esi), %dl
21269104: 46                           	incl	%esi
21269105: 12 d2                        	adcb	%dl, %dl
21269107: 0f 83 df 00 00 00            	jae	0x212691ec <.window+0x1ec>
2126910d: 02 d2                        	addb	%dl, %dl
2126910f: 75 05                        	jne	0x21269116 <.window+0x116>
21269111: 8a 16                        	movb	(%esi), %dl
21269113: 46                           	incl	%esi
21269114: 12 d2                        	adcb	%dl, %dl
21269116: 13 c0                        	adcl	%eax, %eax
21269118: 02 d2                        	addb	%dl, %dl
2126911a: 75 05                        	jne	0x21269121 <.window+0x121>
2126911c: 8a 16                        	movb	(%esi), %dl
2126911e: 46                           	incl	%esi
2126911f: 12 d2                        	adcb	%dl, %dl
21269121: 13 c0                        	adcl	%eax, %eax
21269123: 02 d2                        	addb	%dl, %dl
21269125: 75 05                        	jne	0x2126912c <.window+0x12c>
21269127: 8a 16                        	movb	(%esi), %dl
21269129: 46                           	incl	%esi
2126912a: 12 d2                        	adcb	%dl, %dl
2126912c: 13 c0                        	adcl	%eax, %eax
2126912e: 02 d2                        	addb	%dl, %dl
21269130: 75 05                        	jne	0x21269137 <.window+0x137>
21269132: 8a 16                        	movb	(%esi), %dl
21269134: 46                           	incl	%esi
21269135: 12 d2                        	adcb	%dl, %dl
21269137: 13 c0                        	adcl	%eax, %eax
21269139: 74 06                        	je	0x21269141 <.window+0x141>
2126913b: 57                           	pushl	%edi
2126913c: 2b f8                        	subl	%eax, %edi
2126913e: 8a 07                        	movb	(%edi), %al
21269140: 5f                           	popl	%edi
21269141: 88 07                        	movb	%al, (%edi)
21269143: 47                           	incl	%edi
21269144: bb 02 00 00 00               	movl	$0x2, %ebx
21269149: eb 9b                        	jmp	0x212690e6 <.window+0xe6>
2126914b: b8 01 00 00 00               	movl	$0x1, %eax
21269150: 02 d2                        	addb	%dl, %dl
21269152: 75 05                        	jne	0x21269159 <.window+0x159>
21269154: 8a 16                        	movb	(%esi), %dl
21269156: 46                           	incl	%esi
21269157: 12 d2                        	adcb	%dl, %dl
21269159: 13 c0                        	adcl	%eax, %eax
2126915b: 02 d2                        	addb	%dl, %dl
2126915d: 75 05                        	jne	0x21269164 <.window+0x164>
2126915f: 8a 16                        	movb	(%esi), %dl
21269161: 46                           	incl	%esi
21269162: 12 d2                        	adcb	%dl, %dl
21269164: 72 ea                        	jb	0x21269150 <.window+0x150>
21269166: 2b c3                        	subl	%ebx, %eax
21269168: bb 01 00 00 00               	movl	$0x1, %ebx
2126916d: 75 28                        	jne	0x21269197 <.window+0x197>
2126916f: b9 01 00 00 00               	movl	$0x1, %ecx
21269174: 02 d2                        	addb	%dl, %dl
21269176: 75 05                        	jne	0x2126917d <.window+0x17d>
21269178: 8a 16                        	movb	(%esi), %dl
2126917a: 46                           	incl	%esi
2126917b: 12 d2                        	adcb	%dl, %dl
2126917d: 13 c9                        	adcl	%ecx, %ecx
2126917f: 02 d2                        	addb	%dl, %dl
21269181: 75 05                        	jne	0x21269188 <.window+0x188>
21269183: 8a 16                        	movb	(%esi), %dl
21269185: 46                           	incl	%esi
21269186: 12 d2                        	adcb	%dl, %dl
21269188: 72 ea                        	jb	0x21269174 <.window+0x174>
2126918a: 56                           	pushl	%esi
2126918b: 8b f7                        	movl	%edi, %esi
2126918d: 2b f5                        	subl	%ebp, %esi
2126918f: f3 a4                        	rep		movsb	(%esi), %es:(%edi)
21269191: 5e                           	popl	%esi
21269192: e9 4f ff ff ff               	jmp	0x212690e6 <.window+0xe6>
21269197: 48                           	decl	%eax
21269198: c1 e0 08                     	shll	$0x8, %eax
2126919b: 8a 06                        	movb	(%esi), %al
2126919d: 46                           	incl	%esi
2126919e: 8b e8                        	movl	%eax, %ebp
212691a0: b9 01 00 00 00               	movl	$0x1, %ecx
212691a5: 02 d2                        	addb	%dl, %dl
212691a7: 75 05                        	jne	0x212691ae <.window+0x1ae>
212691a9: 8a 16                        	movb	(%esi), %dl
212691ab: 46                           	incl	%esi
212691ac: 12 d2                        	adcb	%dl, %dl
212691ae: 13 c9                        	adcl	%ecx, %ecx
212691b0: 02 d2                        	addb	%dl, %dl
212691b2: 75 05                        	jne	0x212691b9 <.window+0x1b9>
212691b4: 8a 16                        	movb	(%esi), %dl
212691b6: 46                           	incl	%esi
212691b7: 12 d2                        	adcb	%dl, %dl
212691b9: 72 ea                        	jb	0x212691a5 <.window+0x1a5>
212691bb: 3d 00 7d 00 00               	cmpl	$0x7d00, %eax           # imm = 0x7D00
212691c0: 73 1a                        	jae	0x212691dc <.window+0x1dc>
212691c2: 3d 00 05 00 00               	cmpl	$0x500, %eax            # imm = 0x500
212691c7: 72 0e                        	jb	0x212691d7 <.window+0x1d7>
212691c9: 41                           	incl	%ecx
212691ca: 56                           	pushl	%esi
212691cb: 8b f7                        	movl	%edi, %esi
212691cd: 2b f0                        	subl	%eax, %esi
212691cf: f3 a4                        	rep		movsb	(%esi), %es:(%edi)
212691d1: 5e                           	popl	%esi
212691d2: e9 0f ff ff ff               	jmp	0x212690e6 <.window+0xe6>
212691d7: 83 f8 7f                     	cmpl	$0x7f, %eax
212691da: 77 03                        	ja	0x212691df <.window+0x1df>
212691dc: 83 c1 02                     	addl	$0x2, %ecx
212691df: 56                           	pushl	%esi
212691e0: 8b f7                        	movl	%edi, %esi
212691e2: 2b f0                        	subl	%eax, %esi
212691e4: f3 a4                        	rep		movsb	(%esi), %es:(%edi)
212691e6: 5e                           	popl	%esi
212691e7: e9 fa fe ff ff               	jmp	0x212690e6 <.window+0xe6>
212691ec: 8a 06                        	movb	(%esi), %al
212691ee: 46                           	incl	%esi
212691ef: 33 c9                        	xorl	%ecx, %ecx
212691f1: c0 e8 01                     	shrb	$0x1, %al
212691f4: 74 17                        	je	0x2126920d <.window+0x20d>
212691f6: 83 d1 02                     	adcl	$0x2, %ecx
212691f9: 8b e8                        	movl	%eax, %ebp
212691fb: 56                           	pushl	%esi
212691fc: 8b f7                        	movl	%edi, %esi
212691fe: 2b f0                        	subl	%eax, %esi
21269200: f3 a4                        	rep		movsb	(%esi), %es:(%edi)
21269202: 5e                           	popl	%esi
21269203: bb 01 00 00 00               	movl	$0x1, %ebx
21269208: e9 d9 fe ff ff               	jmp	0x212690e6 <.window+0xe6>
2126920d: 2b 7c 24 28                  	subl	0x28(%esp), %edi
21269211: 89 7c 24 1c                  	movl	%edi, 0x1c(%esp)
21269215: 61                           	popal
21269216: c2 08 00                     	retl	$0x8
21269219: d3 e0                        	shll	%cl, %eax
2126921b: b1 d1                        	movb	$-0x2f, %cl
2126921d: e9 f2 ed ee ff               	jmp	0x21158014
21269222: e9 38 38 16 53               	jmp	0x743cca5f <.window+0x53163a5f>
21269227: 01 bf c7 f0 52 08            	addl	%edi, 0x852f0c7(%edi)
2126922d: d7                           	xlatb
2126922e: 56                           	pushl	%esi
2126922f: 0e                           	pushl	%cs
21269230: 13 32                        	adcl	(%edx), %esi
21269232: e7 1d                        	outl	%eax, $0x1d
21269234: 11 ab ff 38 01 43            	adcl	%ebp, 0x430138ff(%ebx)
2126923a: e2 98                        	loop	0x212691d4 <.window+0x1d4>
2126923c: 28 24 fc                     	subb	%ah, (%esp,%edi,8)
2126923f: 8f 01                        	popl	(%ecx)
21269241: 7f 00                        	jg	0x21269243 <.window+0x243>
21269243: 54                           	pushl	%esp
21269244: 68 65 6d 69 64               	pushl	$0x64696d65             # imm = 0x64696D65
21269249: 70 61                        	jo	0x212692ac <.window+0x2ac>
2126924b: 8d 7d d4                     	leal	-0x2c(%ebp), %edi
2126924e: 70 01                        	jo	0x21269251 <.window+0x251>
21269250: 85 75 c4                     	testl	%esi, -0x3c(%ebp)
21269253: 64 8b 70 af                  	movl	%fs:-0x51(%eax), %esi
21269257: 34 92                        	xorb	$-0x6e, %al
21269259: 03 7a 94                     	addl	-0x6c(%edx), %edi
2126925c: a0 25 75 73 0e               	movb	0xe737525, %al
21269261: 65 72 61                     	jb	0x212692c5 <.window+0x2c5>
21269264: 70 2e                        	jo	0x21269294 <.window+0x294>
21269266: 64 8e 74 df 0f               	<unknown>
2126926b: 5c                           	popl	%esp
2126926c: 52                           	pushl	%edx
2126926d: 9f                           	lahf
2126926e: b7 0e                        	movb	$0xe, %bh
21269270: ff 4c 41 20                  	decl	0x20(%ecx,%eax,2)
21269274: 2e f4                        	hlt
21269276: 78 f9                        	js	0x21269271 <.window+0x271>
21269278: 4e                           	decl	%esi
21269279: 84 a8 60 24 61 05            	testb	%ch, 0x5612460(%eax)
2126927f: f0                           	lock
21269280: fd                           	std
21269281: 66 71 03                     	jno	0x21269287 <.window+0x287>
21269284: e1 0b                        	loope	0x21269291 <.window+0x291>
21269286: ef                           	outl	%eax, %dx
21269287: c8 35 b8 43                  	enter	$-0x47cb, $0x43         # imm = 0xB835
2126928b: aa                           	stosb	%al, %es:(%edi)
2126928c: 13 4a 05                     	adcl	0x5(%edx), %ecx
2126928f: ca 00 ae                     	lretl	$-0x5200                # imm = 0xAE00
21269292: e9 1a ac 10 36               	jmp	0x57373eb1 <.window+0x3610aeb1>
21269297: 02 fb                        	addb	%bl, %bh
21269299: 85 a0 08 7e 84 1c            	testl	%esp, 0x1c847e08(%eax)
2126929f: 89 e8                        	movl	%ebp, %eax
212692a1: 8e e2                        	movl	%edx, %fs
212692a3: 60                           	pushal
212692a4: 94                           	xchgl	%esp, %eax
212692a5: 0e                           	pushl	%cs
212692a6: 00 5d 81                     	addb	%bl, -0x7f(%ebp)
212692a9: ed                           	inl	%dx, %eax
212692aa: 47                           	incl	%edi
212692ab: 16                           	pushl	%ss
212692ac: 06                           	pushl	%es
212692ad: 11 fe                        	adcl	%edi, %esi
212692af: 95                           	xchgl	%ebp, %eax
212692b0: 30 49 0f                     	xorb	%cl, 0xf(%ecx)
212692b3: 0d b5 bd 09 88               	orl	$0x8809bdb5, %eax       # imm = 0x8809BDB5
212692b8: 85 1d f9 11 9d 71            	testl	%ebx, 0x719d11f9
212692be: ea 21 bd 69 0e 02 b8         	ljmpl	$-0x47fe, $0xe69bd21    # imm = 0xB802
                                                                        # imm = 0xE69BD21
212692c5: 80 34 85 c0 74 0d 07 8b      	xorb	$-0x75, 0x70d74c0(,%eax,4)
212692cd: 44                           	incl	%esp
212692ce: 24 2c                        	andb	$0x2c, %al
212692d0: 83 9a 2b 06 08 eb 04         	sbbl	$0x4, -0x14f7f9d5(%edx)
212692d7: 1b fd                        	sbbl	%ebp, %edi
212692d9: 88 58 31                     	movb	%bl, 0x31(%eax)
212692dc: 15 06 83 bd 9d               	adcl	$0x9dbd8306, %eax       # imm = 0x9DBD8306
212692e1: 0d e0 74 7f 0c               	orl	$0xc7f74e0, %eax        # imm = 0xC7F74E0
212692e6: 72 c5                        	jb	0x212692ad <.window+0x2ad>
212692e8: 54                           	pushl	%esp
212692e9: d4 2d                        	aam	$0x2d
212692eb: c2 f7 c0                     	retl	$-0x3f09                # imm = 0xC0F7
212692ee: 6a 45                        	pushl	$0x45
212692f0: 30 e8                        	xorb	%ch, %al
212692f2: a3 15 68 9a 74               	movl	%eax, 0x749a6815
212692f7: 3d 83 07 21 df               	cmpl	$0xdf210783, %eax       # imm = 0xDF210783
212692fc: 03 25 4b 89 0a d2            	addl	-0x2df576b5, %esp
21269302: d5 27                        	aad	$0x27
21269304: e9 99 15 b5 f6               	jmp	0x17dba8a2
21269309: 02 55 89                     	addb	-0x77(%ebp), %dl
2126930c: e5 83                        	inl	$0x83, %eax
2126930e: ec                           	inb	%dx, %al
2126930f: 28 4c 10 04                  	subb	%cl, 0x4(%eax,%edx)
21269313: 5a                           	popl	%edx
21269314: 81 ea 57 17 41 d3            	subl	$0xd3411757, %edx       # imm = 0xD3411757
2126931a: c7 45 fc 43 10 8b 3e         	movl	$0x3e8b1043, -0x4(%ebp) # imm = 0x3E8B1043
21269321: 0e                           	pushl	%cs
21269322: 40                           	incl	%eax
21269323: e3 08                        	jecxz	0x2126932d <.window+0x32d>
21269325: 81 7d f3 80 19 1d 74         	cmpl	$0x741d1980, -0xd(%ebp) # imm = 0x741D1980
2126932c: 0f 20 08                     	<unknown>
2126932f: fc                           	cld
21269330: 83 c1 92                     	addl	$-0x6e, %ecx
21269333: 32 61 ff                     	xorb	-0x1(%ecx), %ah
21269336: 12 43 eb                     	adcb	-0x15(%ebx), %al
21269339: e1 8d                        	loope	0x212692c8 <.window+0x2c8>
2126933b: 36 f8                        	clc
2126933d: 61                           	popal
2126933e: 26 d0 c9                     	rorb	%cl
21269341: c2 50 04                     	retl	$0x450                  # imm = 0x450
21269344: 46                           	incl	%esi
21269345: 81 34 ec 84 4b 72 49         	xorl	$0x49724b84, (%esp,%ebp,8) # imm = 0x49724B84
2126934c: a0 20 8d 85 7c               	movb	0x7c858d20, %al
21269351: ff c2                        	incl	%edx
21269353: 02 8b 5d 08 b1 50            	addb	0x50b1085d(%ebx), %cl
21269359: 4d                           	decl	%ebp
2126935a: dc d1                        	<unknown>
2126935c: c3                           	retl
2126935d: 0f 88 18 41 89 15            	js	0x36afd47b <.window+0x1589447b>
21269363: 54                           	pushl	%esp
21269364: 85 75 ec                     	testl	%esi, -0x14(%ebp)
21269367: 31 1b                        	xorl	%ebx, (%ebx)
21269369: 8d ba 47 58 65 b5            	leal	-0x4a9aa7b9(%edx), %edi
2126936f: 01 31                        	addl	%esi, (%ecx)
21269371: 8a 0e                        	movb	(%esi), %cl
21269373: bb f4 24 24 b8               	movl	$0xb82424f4, %ebx       # imm = 0xB82424F4
21269378: 03 ab 37 54 78 d3            	addl	-0x2c87abc9(%ebx), %ebp
2126937e: d0 f3                        	<unknown>
21269380: 0f 0e                        	femms
21269382: 08 4b 75                     	orb	%cl, 0x75(%ebx)
21269385: f7 c1 af c3 47 46            	testl	$0x4647c3af, %ecx       # imm = 0x4647C3AF
2126938b: a2 83 3d 54 f9               	movb	%al, 0xf9543d83
21269390: 3c d7                        	cmpb	$-0x29, %al
21269392: 50                           	pushl	%eax
21269393: 61                           	popal
21269394: 7b b9                        	jnp	0x2126934f <.window+0x34f>
21269396: e0 70                        	loopne	0x21269408 <.window+0x408>
21269398: c2 7f bd                     	retl	$-0x4281                # imm = 0xBD7F
2126939b: 1d 18 00 fe 0f               	sbbl	$0xffe0018, %eax        # imm = 0xFFE0018
212693a0: 47                           	incl	%edi
212693a1: 49                           	decl	%ecx
212693a2: 0e                           	pushl	%cs
212693a3: 75 fa                        	jne	0x2126939f <.window+0x39f>
212693a5: b9 22 2e 6a e0               	movl	$0xe06a2e22, %ecx       # imm = 0xE06A2E22
212693aa: bb 01 81 06 f1               	movl	$0xf1068101, %ebx       # imm = 0xF1068101
212693af: 3b 82 eb 6e 02 c0            	cmpl	-0x3ffd9115(%edx), %eax
212693b5: 8e 86 7c 1a 07 13            	movw	0x13071a7c(%esi), %es
212693bb: 12 51 65                     	adcb	0x65(%ecx), %dl
212693be: 1b 75 1d                     	sbbl	0x1d(%ebp), %esi
212693c1: ff 72 8a                     	pushl	-0x76(%edx)
212693c4: 26 85 07                     	testl	%eax, %es:(%edi)
212693c7: e9 03 05 59 8b               	jmp	0xac7f98cf <.window+0xffffffff8b5908cf>
212693cc: f9                           	stc
212693cd: c3                           	retl
212693ce: 0f 07                        	sysretl
212693d0: 11 7b 92                     	adcl	%edi, -0x6e(%ebx)
212693d3: e7 4e                        	outl	%eax, $0x4e
212693d5: f0                           	lock
212693d6: b8 08 99 82 01               	movl	$0x1829908, %eax        # imm = 0x1829908
212693db: d5 dd                        	aad	$-0x23
212693dd: 09 8a 47 ea 10 83            	orl	%ecx, -0x7cef15b9(%edx)
212693e3: 27                           	daa
212693e4: 58                           	popl	%eax
212693e5: a7                           	cmpsl	%es:(%edi), (%esi)
212693e6: b8 07 f0 f1 2f               	movl	$0x2ff1f007, %eax       # imm = 0x2FF1F007
212693eb: 04 3e                        	addb	$0x3e, %al
212693ed: bb 2e 80 cd f6               	movl	$0xf6cd802e, %ebx       # imm = 0xF6CD802E
212693f2: 55                           	pushl	%ebp
212693f3: c0 5c 2a d1 33               	rcrb	$0x33, -0x2f(%edx,%ebp)
212693f8: 8c e0                        	movl	%fs, %eax
212693fa: 72 f1                        	jb	0x212693ed <.window+0x3ed>
212693fc: 7d d4                        	jge	0x212693d2 <.window+0x3d2>
212693fe: 01 67 bc                     	addl	%esp, -0x44(%edi)
