
/Users/jun/Documents/lrmm/client-test/猎人mm客户端/mss32.dll:	file format coff-i386

Disassembly of section    :

2110b1f0 <_AIL_stream_loop_count@4>:
2110b1f0: a0 24 df 4a f5               	movb	0xf54adf24, %al
2110b1f5: 7a f2                        	jp	0x2110b1e9 <_AIL_stream_playback_rate@4+0xa9>
2110b1f7: d9 27                        	fldenv	(%edi)
2110b1f9: dd 4d 41                     	fisttpll	0x41(%ebp)
2110b1fc: 78 da                        	js	0x2110b1d8 <_AIL_stream_playback_rate@4+0x98>
2110b1fe: b3 7a                        	movb	$0x7a, %bl
2110b200: e9 12 a0 0f e9               	jmp	0xa205217
2110b205: 9d                           	popfl
2110b206: d8 0b                        	fmuls	(%ebx)
2110b208: e1 4b                        	loope	0x2110b255 <_AIL_stream_loop_count@4+0x65>
2110b20a: 70 8d                        	jo	0x2110b199 <_AIL_stream_playback_rate@4+0x59>
2110b20c: aa                           	stosb	%al, %es:(%edi)
2110b20d: 66 bc 7e 7d                  	movw	$0x7d7e, %sp            # imm = 0x7D7E
2110b211: 95                           	xchgl	%ebp, %eax
2110b212: 7c 5f                        	jl	0x2110b273 <_AIL_stream_loop_count@4+0x83>
2110b214: db 7a 80                     	fstpt	-0x80(%edx)
2110b217: 4a                           	decl	%edx
2110b218: 31 82 17 59 34 96            	xorl	%eax, -0x69cba6e9(%edx)
2110b21e: 87 5c a4 cd                  	xchgl	%ebx, -0x33(%esp,%eiz,4)
2110b222: 2d c7 97 55 c6               	subl	$0xc65597c7, %eax       # imm = 0xC65597C7
2110b227: 59                           	popl	%ecx
2110b228: 7c 00                        	jl	0x2110b22a <_AIL_stream_loop_count@4+0x3a>
2110b22a: d0 bf 82 f4 72 62            	sarb	0x6272f482(%edi)
2110b230: 4a                           	decl	%edx
2110b231: be bc e9 60 85               	movl	$0x8560e9bc, %esi       # imm = 0x8560E9BC
2110b236: 8c 22                        	movw	%fs, (%edx)
2110b238: a1 17 70 fe 01               	movl	0x1fe7017, %eax
2110b23d: 94                           	xchgl	%esp, %eax
2110b23e: 99                           	cltd
2110b23f: 14 21                        	adcb	$0x21, %al
2110b241: 77 85                        	ja	0x2110b1c8 <_AIL_stream_playback_rate@4+0x88>
2110b243: 7f 2d                        	jg	0x2110b272 <_AIL_stream_loop_count@4+0x82>
2110b245: 89 f4                        	movl	%esi, %esp
2110b247: 67 70 c8                     	addr16		jo	0x2110b212 <_AIL_stream_loop_count@4+0x22>
2110b24a: d4 d9                        	aam	$-0x27
2110b24c: 89 6e 3d                     	movl	%ebp, 0x3d(%esi)
2110b24f: 22 69 05                     	andb	0x5(%ecx), %ch
2110b252: 1f                           	popl	%ds
2110b253: e5 cf                        	inl	$0xcf, %eax
2110b255: 04 8e                        	addb	$-0x72, %al
2110b257: 42                           	incl	%edx
2110b258: a5                           	movsl	(%esi), %es:(%edi)
2110b259: b1 62                        	movb	$0x62, %cl
2110b25b: 8a 53 9c                     	movb	-0x64(%ebx), %dl
2110b25e: d2 5f 82                     	rcrb	%cl, -0x7e(%edi)
2110b261: 03 a1 4d c5 cd ad            	addl	-0x52323ab3(%ecx), %esp
2110b267: a0 2c da 57 e3               	movb	0xe357da2c, %al
2110b26c: 2d 52 ae b1 79               	subl	$0x79b1ae52, %eax       # imm = 0x79B1AE52
2110b271: d2 9d 96 f7 23 24            	rcrb	%cl, 0x2423f796(%ebp)
2110b277: b0 d9                        	movb	$-0x27, %al
2110b279: bc c3 4f 86 37               	movl	$0x37864fc3, %esp       # imm = 0x37864FC3
2110b27e: 9c                           	pushfl
2110b27f: 8d 44 a3 27                  	leal	0x27(%ebx,%eiz,4), %eax
2110b283: 83 92 4b 97 a3 60 f5         	adcl	$-0xb, 0x60a3974b(%edx)
2110b28a: 88 0e                        	movb	%cl, (%esi)
2110b28c: f5                           	cmc
2110b28d: 8e fd                        	<unknown>
2110b28f: 89 46 2a                     	movl	%eax, 0x2a(%esi)
2110b292: 8d 6e 22                     	leal	0x22(%esi), %ebp
2110b295: 09 7c 8a 4e                  	orl	%edi, 0x4e(%edx,%ecx,4)
2110b299: e9 b7 8c 26 70               	jmp	0x91373f55
2110b29e: e7 e5                        	outl	%eax, $0xe5

2110b2a0 <_AIL_set_stream_loop_block@12>:
2110b2a0: bb 78 76 5f ba               	movl	$0xba5f7678, %ebx       # imm = 0xBA5F7678
2110b2a5: ee                           	outb	%al, %dx
2110b2a6: bf 91 0a 4f cb               	movl	$0xcb4f0a91, %edi       # imm = 0xCB4F0A91
2110b2ab: c3                           	retl
2110b2ac: 1c 92                        	sbbb	$-0x6e, %al
2110b2ae: 67 1d 32 af 27 fc            	addr16		sbbl	$0xfc27af32, %eax # imm = 0xFC27AF32
2110b2b4: ce                           	into
2110b2b5: 34 c7                        	xorb	$-0x39, %al
2110b2b7: 8a 3c a4                     	movb	(%esp,%eiz,4), %bh
2110b2ba: cd 9b                        	int	$0x9b
2110b2bc: 6d                           	insl	%dx, %es:(%edi)
2110b2bd: b4 eb                        	movb	$-0x15, %ah
2110b2bf: 33 80 d2 92 4f 11            	xorl	0x114f92d2(%eax), %eax
2110b2c5: e6 8c                        	outb	%al, $0x8c
2110b2c7: e7 7c                        	outl	%eax, $0x7c
2110b2c9: b0 f8                        	movb	$-0x8, %al
2110b2cb: 3d 8d a1 f5 d4               	cmpl	$0xd4f5a18d, %eax       # imm = 0xD4F5A18D
2110b2d0: 86 53 24                     	xchgb	%dl, 0x24(%ebx)
2110b2d3: 79 f9                        	jns	0x2110b2ce <_AIL_set_stream_loop_block@12+0x2e>
2110b2d5: c6 c1 31                     	movb	$0x31, %cl
2110b2d8: ae                           	scasb	%es:(%edi), %al
2110b2d9: bf 27 89 c9 f6               	movl	$0xf6c98927, %edi       # imm = 0xF6C98927
2110b2de: 66 4b                        	decw	%bx
2110b2e0: 47                           	incl	%edi
2110b2e1: 11 c9                        	adcl	%ecx, %ecx
2110b2e3: 09 3c b7                     	orl	%edi, (%edi,%esi,4)
2110b2e6: b7 db                        	movb	$-0x25, %bh
2110b2e8: c4 78 57                     	lesl	0x57(%eax), %edi
2110b2eb: 9e                           	sahf
2110b2ec: a7                           	cmpsl	%es:(%edi), (%esi)
2110b2ed: 88 38                        	movb	%bh, (%eax)
2110b2ef: 43                           	incl	%ebx
2110b2f0: 98                           	cwtl
2110b2f1: 00 fb                        	addb	%bh, %bl
2110b2f3: 3e 2f                        	das
2110b2f5: 7a 6b                        	jp	0x2110b362 <_AIL_set_stream_loop_count@8+0x22>
2110b2f7: 8f 74 53                     	<unknown>
2110b2fa: 90                           	nop
2110b2fb: cf                           	iretl
2110b2fc: d4 d6                        	aam	$-0x2a
2110b2fe: 40                           	incl	%eax
2110b2ff: 87 51 c1                     	xchgl	%edx, -0x3f(%ecx)
2110b302: d0 5f fc                     	rcrb	-0x4(%edi)
2110b305: ba b2 cc c5 ae               	movl	$0xaec5ccb2, %edx       # imm = 0xAEC5CCB2
2110b30a: ea 4f 72 31 fc fe 62         	ljmpl	$0x62fe, $0xfc31724f    # imm = 0x62FE
                                                                        # imm = 0xFC31724F
2110b311: 0d 95 52 3a a3               	orl	$0xa33a5295, %eax       # imm = 0xA33A5295
2110b316: 6f                           	outsl	(%esi), %dx
2110b317: 93                           	xchgl	%ebx, %eax
2110b318: 71 d5                        	jno	0x2110b2ef <_AIL_set_stream_loop_block@12+0x4f>
2110b31a: c9                           	leave
2110b31b: 0b 26                        	orl	(%esi), %esp
2110b31d: 3f                           	aas
2110b31e: 58                           	popl	%eax
2110b31f: b0 6c                        	movb	$0x6c, %al
2110b321: 01 79 56                     	addl	%edi, 0x56(%ecx)
2110b324: 3b e3                        	cmpl	%ebx, %esp
2110b326: 50                           	pushl	%eax
2110b327: e0 cd                        	loopne	0x2110b2f6 <_AIL_set_stream_loop_block@12+0x56>
2110b329: 2c 78                        	subb	$0x78, %al
2110b32b: 06                           	pushl	%es
2110b32c: c2 aa 46                     	retl	$0x46aa                 # imm = 0x46AA
2110b32f: f9                           	stc
2110b330: 90                           	nop
2110b331: 56                           	pushl	%esi
2110b332: 60                           	pushal
2110b333: 70 84                        	jo	0x2110b2b9 <_AIL_set_stream_loop_block@12+0x19>
2110b335: 2c 6e                        	subb	$0x6e, %al
2110b337: d5 7f                        	aad	$0x7f
2110b339: e3 15                        	jecxz	0x2110b350 <_AIL_set_stream_loop_count@8+0x10>
2110b33b: fa                           	cli
2110b33c: fc                           	cld
2110b33d: 33 57 2f                     	xorl	0x2f(%edi), %edx

2110b340 <_AIL_set_stream_loop_count@8>:
2110b340: 71 ce                        	jno	0x2110b310 <_AIL_set_stream_loop_block@12+0x70>
2110b342: 47                           	incl	%edi
2110b343: 12 e2                        	adcb	%dl, %ah
2110b345: 94                           	xchgl	%esp, %eax
2110b346: 00 91 60 bb e7 6e            	addb	%dl, 0x6ee7bb60(%ecx)
2110b34c: 3a c7                        	cmpb	%bh, %al
2110b34e: b6 f4                        	movb	$-0xc, %dh
2110b350: 84 71 94                     	testb	%dh, -0x6c(%ecx)
2110b353: 01 32                        	addl	%esi, (%edx)
2110b355: 24 50                        	andb	$0x50, %al
2110b357: 6b 20 54                     	imull	$0x54, (%eax), %esp
2110b35a: d0 2d 1f 95 a9 4e            	shrb	0x4ea9951f
2110b360: 5f                           	popl	%edi
2110b361: a1 cc ee 18 fb               	movl	0xfb18eecc, %eax
2110b366: b4 a5                        	movb	$-0x5b, %ah
2110b368: 47                           	incl	%edi
2110b369: d6                           	salc
2110b36a: 95                           	xchgl	%ebp, %eax
2110b36b: fa                           	cli
2110b36c: 22 46 46                     	andb	0x46(%esi), %al
2110b36f: 2f                           	das
2110b370: 2f                           	das
2110b371: 89 57 84                     	movl	%edx, -0x7c(%edi)
2110b374: 58                           	popl	%eax
2110b375: 06                           	pushl	%es
2110b376: 7d 45                        	jge	0x2110b3bd <_AIL_set_stream_loop_count@8+0x7d>
2110b378: f3 23 73 e0                  	rep		andl	-0x20(%ebx), %esi
2110b37c: 50                           	pushl	%eax
2110b37d: d3 50 d6                     	rcll	%cl, -0x2a(%eax)
2110b380: bb ba 74 53 41               	movl	$0x415374ba, %ebx       # imm = 0x415374BA
2110b385: 75 64                        	jne	0x2110b3eb <_AIL_stream_status@4+0x1b>
2110b387: cf                           	iretl
2110b388: d0 4e 5f                     	rorb	0x5f(%esi)
2110b38b: 78 ce                        	js	0x2110b35b <_AIL_set_stream_loop_count@8+0x1b>
2110b38d: 8b e1                        	movl	%ecx, %esp
2110b38f: 73 f6                        	jae	0x2110b387 <_AIL_set_stream_loop_count@8+0x47>
2110b391: da 5f 3b                     	ficompl	0x3b(%edi)
2110b394: d1 0f                        	rorl	(%edi)
2110b396: 64 9e                        	sahf
2110b398: e6 14                        	outb	%al, $0x14
2110b39a: 0e                           	pushl	%cs
2110b39b: b4 0d                        	movb	$0xd, %ah
2110b39d: 14 c6                        	adcb	$-0x3a, %al
2110b39f: 4c                           	decl	%esp
2110b3a0: cf                           	iretl
2110b3a1: 7e 91                        	jle	0x2110b334 <_AIL_set_stream_loop_block@12+0x94>
2110b3a3: aa                           	stosb	%al, %es:(%edi)
2110b3a4: c1 4b 91 00                  	rorl	$0x0, -0x6f(%ebx)
2110b3a8: a4                           	movsb	(%esi), %es:(%edi)
2110b3a9: 27                           	daa
2110b3aa: 9e                           	sahf
2110b3ab: 9a 6a 9a 0a f2 10 28         	lcalll	$0x2810, $0xf20a9a6a    # imm = 0x2810
                                                                        # imm = 0xF20A9A6A
2110b3b2: 99                           	cltd
2110b3b3: 99                           	cltd
2110b3b4: df a3 a2 ef 44 06            	fbld	0x644efa2(%ebx)
2110b3ba: fe 9b 59 85 9c 50            	<unknown>
2110b3c0: cf                           	iretl
2110b3c1: c5 95 98 69 af 24            	ldsl	0x24af6998(%ebp), %edx
2110b3c7: c8 5d 50 00                  	enter	$0x505d, $0x0           # imm = 0x505D
2110b3cb: 4b                           	decl	%ebx
2110b3cc: a4                           	movsb	(%esi), %es:(%edi)
2110b3cd: a5                           	movsl	(%esi), %es:(%edi)
2110b3ce: 34 e9                        	xorb	$-0x17, %al

2110b3d0 <_AIL_stream_status@4>:
2110b3d0: 0f 7c                        	<unknown>
2110b3d2: a4                           	movsb	(%esi), %es:(%edi)
2110b3d3: 57                           	pushl	%edi
2110b3d4: 4a                           	decl	%edx
2110b3d5: eb 53                        	jmp	0x2110b42a <_AIL_stream_status@4+0x5a>
2110b3d7: 84 18                        	testb	%bl, (%eax)
2110b3d9: 46                           	incl	%esi
2110b3da: 9d                           	popfl
2110b3db: 5d                           	popl	%ebp
2110b3dc: 92                           	xchgl	%edx, %eax
2110b3dd: 5a                           	popl	%edx
2110b3de: 2b a3 3e 25 dc 6c            	subl	0x6cdc253e(%ebx), %esp
2110b3e4: 5e                           	popl	%esi
2110b3e5: 3c fe                        	cmpb	$-0x2, %al
2110b3e7: 6e                           	outsb	(%esi), %dx
2110b3e8: 75 b5                        	jne	0x2110b39f <_AIL_set_stream_loop_count@8+0x5f>
2110b3ea: c7 9c 09 6e b8 cc ae         	<unknown>
2110b3f1: 3b cf                        	cmpl	%edi, %ecx
2110b3f3: 8a 83 0d a4 4e 36            	movb	0x364ea40d(%ebx), %al
2110b3f9: 4a                           	decl	%edx
2110b3fa: 47                           	incl	%edi
2110b3fb: d5 1a                        	aad	$0x1a
2110b3fd: 0e                           	pushl	%cs
2110b3fe: 7c 9d                        	jl	0x2110b39d <_AIL_set_stream_loop_count@8+0x5d>
2110b400: 2e bc 65 b3 8f a8            	movl	$0xa88fb365, %esp       # imm = 0xA88FB365
2110b406: ee                           	outb	%al, %dx
2110b407: 6a e0                        	pushl	$-0x20
2110b409: 50                           	pushl	%eax
2110b40a: c3                           	retl
2110b40b: dd 0e                        	fisttpll	(%esi)
2110b40d: e6 c1                        	outb	%al, $0xc1
2110b40f: 9b                           	wait
2110b410: 3e e8 59 8f b8 4e            	calll	0x6fc9436f
2110b416: 54                           	pushl	%esp
2110b417: 13 4e 11                     	adcl	0x11(%esi), %ecx
2110b41a: 34 e8                        	xorb	$-0x18, %al
2110b41c: 0f 06                        	clts
2110b41e: 28 f1                        	subb	%dh, %cl
2110b420: 66 de 04 c5 3f eb 17 44      	fiadds	0x4417eb3f(,%eax,8)
2110b428: 5a                           	popl	%edx
2110b429: 73 60                        	jae	0x2110b48b <_AIL_set_stream_position@8+0xb>
2110b42b: 44                           	incl	%esp
2110b42c: 19 bb fd f3 02 f9            	sbbl	%edi, -0x6fd0c03(%ebx)
2110b432: 80 78 5a 32                  	cmpb	$0x32, 0x5a(%eax)
2110b436: 7b b4                        	jnp	0x2110b3ec <_AIL_stream_status@4+0x1c>
2110b438: 7b 81                        	jnp	0x2110b3bb <_AIL_set_stream_loop_count@8+0x7b>
2110b43a: 45                           	incl	%ebp
2110b43b: 2c a6                        	subb	$-0x5a, %al
2110b43d: 88 eb                        	movb	%ch, %bl
2110b43f: d7                           	xlatb
2110b440: b3 8d                        	movb	$-0x73, %bl
2110b442: a7                           	cmpsl	%es:(%edi), (%esi)
2110b443: fb                           	sti
2110b444: 45                           	incl	%ebp
2110b445: f4                           	hlt
2110b446: 28 36                        	subb	%dh, (%esi)
2110b448: 2f                           	das
2110b449: ca 6c 81                     	lretl	$-0x7e94                # imm = 0x816C
2110b44c: d0 7b cb                     	sarb	-0x35(%ebx)
2110b44f: f6 8c 62 ed 14 c2 79         	<unknown>
2110b456: a4                           	movsb	(%esi), %es:(%edi)
2110b457: 00 e6                        	addb	%ah, %dh
2110b459: c5 dc 51 92 22 96 7e d5      	<unknown>
2110b461: d8 df                        	fcomp	%st(7)
2110b463: a7                           	cmpsl	%es:(%edi), (%esi)
2110b464: 5d                           	popl	%ebp
2110b465: 3b eb                        	cmpl	%ebx, %ebp
2110b467: e9 f3 85 36 e6               	jmp	0x7473a5f
2110b46c: b4 99                        	movb	$-0x67, %ah
2110b46e: 86 10                        	xchgb	%dl, (%eax)
2110b470: 1a 8a 1a a4 bb b0            	sbbb	-0x4f445be6(%edx), %cl
2110b476: 49                           	decl	%ecx
2110b477: 7a 00                        	jp	0x2110b479 <_AIL_stream_status@4+0xa9>
2110b479: 01 43 f0                     	addl	%eax, -0x10(%ebx)
2110b47c: 66 99                        	cwtd
2110b47e: 45                           	incl	%ebp
2110b47f: 8d 35 67 a8 64 11            	leal	0x1164a867, %esi
