0807a460 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)>:
 807a460:      	push	ebp
 807a461:      	mov	ebp, esp
 807a463:      	sub	esp, 0x28
 807a466:      	mov	edx, dword ptr [ebp + 0x10]
 807a469:      	mov	dword ptr [ebp - 0x4], edi
 807a46c:      	mov	eax, dword ptr [ebp + 0xc]
 807a46f:      	movzx	ecx, byte ptr [ebp + 0x1c]
 807a473:      	mov	edi, dword ptr [ebp + 0x20]
 807a476:      	cmp	dl, 0x3
 807a479:      	mov	dword ptr [ebp - 0x8], esi
 807a47c:      	movzx	esi, word ptr [ebp + 0x18]
 807a480:      	mov	dword ptr [ebp - 0xc], ebx
 807a483:      	mov	word ptr [ebp - 0x12], ax
 807a487:      	mov	byte ptr [ebp - 0xd], cl
 807a48a:      	mov	word ptr [edi + 0x2c], ax
 807a48e:      	mov	byte ptr [edi + 0x84], dl
 807a494:      	je	0x807a4c7 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x67>
 807a496:      	cmp	dl, 0x4
 807a499:      	je	0x807a5a4 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x144>
 807a49f:      	xor	eax, eax
 807a4a1:      	cmp	dl, 0x2
 807a4a4:      	jbe	0x807a4b3 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x53>
 807a4a6:      	mov	ebx, dword ptr [ebp - 0xc]
 807a4a9:      	mov	esi, dword ptr [ebp - 0x8]
 807a4ac:      	mov	edi, dword ptr [ebp - 0x4]
 807a4af:      	mov	esp, ebp
 807a4b1:      	pop	ebp
 807a4b2:      	ret
 807a4b3:      	movzx	eax, word ptr [ebp - 0x12]
 807a4b7:      	cmp	eax, dword ptr [0x9100424]
 807a4bd:      	jl	0x807a697 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x237>
 807a4c3:      	xor	eax, eax
 807a4c5:      	jmp	0x807a4a6 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x46>
 807a4c7:      	movzx	eax, word ptr [ebp - 0x12]
 807a4cb:      	cmp	eax, dword ptr [0x9100424]
 807a4d1:      	jge	0x807a4c3 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x63>
 807a4d3:      	imul	ebx, eax, 0x1da90
 807a4d9:      	movzx	eax, cl
 807a4dc:      	lea	eax, [eax + 2*eax]
 807a4df:      	lea	eax, [ebx + 4*eax]
 807a4e2:      	add	eax, dword ptr [0x91005dc]
 807a4e8:      	movzx	eax, byte ptr [eax + 0x1884a]
 807a4ef:      	mov	byte ptr [edi + 0x1c], al
 807a4f2:      	mov	eax, ebx
 807a4f4:      	add	eax, dword ptr [0x91005dc]
 807a4fa:      	lea	edx, [eax + 0xbe]
 807a500:      	mov	eax, dword ptr [eax + 0xbe]
 807a506:      	mov	dword ptr [edi], eax
 807a508:      	mov	eax, dword ptr [edx + 0x4]
 807a50b:      	mov	dword ptr [edi + 0x4], eax
 807a50e:      	mov	eax, dword ptr [edx + 0x8]
 807a511:      	mov	dword ptr [edi + 0x8], eax
 807a514:      	mov	eax, dword ptr [edx + 0xc]
 807a517:      	mov	dword ptr [edi + 0xc], eax
 807a51a:      	mov	eax, dword ptr [edx + 0x10]
 807a51d:      	mov	dword ptr [edi + 0x10], eax
 807a520:      	mov	eax, dword ptr [edx + 0x14]
 807a523:      	mov	dword ptr [edi + 0x14], eax
 807a526:      	mov	eax, dword ptr [edx + 0x18]
 807a529:      	mov	edx, dword ptr [0x91005dc]
 807a52f:      	mov	dword ptr [edi + 0x18], eax
 807a532:      	movzx	eax, byte ptr [ebx + edx + 0x8a]
 807a53a:      	mov	dword ptr [edi + 0x20], eax
 807a53d:      	movzx	eax, byte ptr [ebx + edx + 0x8b]
 807a545:      	mov	dword ptr [edi + 0x24], eax
 807a548:      	movzx	eax, byte ptr [ebx + edx + 0x8]
 807a54d:      	lea	edx, [edi + 0x32]
 807a550:      	mov	byte ptr [edi + 0x2e], al
 807a553:      	mov	eax, dword ptr [0x91005dc]
 807a558:      	movzx	eax, word ptr [ebx + eax + 0x88]
 807a560:      	mov	word ptr [edi + 0x28], ax
 807a564:      	mov	eax, ebx
 807a566:      	add	eax, dword ptr [0x91005dc]
 807a56c:      	mov	dword ptr [esp + 0x8], 0x52
 807a574:      	mov	dword ptr [esp], edx
 807a577:      	add	eax, 0x1af5a
 807a57c:      	mov	dword ptr [esp + 0x4], eax
 807a580:      	call	0x804cac8 <memcpy@plt>
 807a585:      	mov	eax, dword ptr [0x91005dc]
 807a58a:      	movzx	eax, word ptr [ebx + eax + 0x8e]
 807a592:      	mov	byte ptr [edi + 0x2a], 0x1
 807a596:      	mov	word ptr [edi + 0x30], ax
 807a59a:      	mov	eax, 0x1
 807a59f:      	jmp	0x807a4a6 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x46>
 807a5a4:      	cmp	word ptr [ebp - 0x12], 0x3ff
 807a5aa:      	ja	0x807a4c3 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x63>
 807a5b0:      	movzx	ecx, word ptr [ebp - 0x12]
 807a5b4:      	movzx	ebx, si
 807a5b7:      	movzx	edx, byte ptr [ebx + 0x825c000]
 807a5be:      	movzx	eax, byte ptr [ebp - 0xd]
 807a5c2:      	imul	ecx, ecx, 0x524
 807a5c8:      	imul	edx, edx, 0x2ba25c
 807a5ce:      	lea	eax, [eax + 2*eax]
 807a5d1:      	lea	eax, [ecx + 4*eax]
 807a5d4:      	add	eax, edx
 807a5d6:      	add	eax, dword ptr [0x91005e0]
 807a5dc:      	movzx	eax, byte ptr [eax + 0x10e4c6]
 807a5e3:      	mov	byte ptr [edi + 0x1c], al
 807a5e6:      	movzx	eax, byte ptr [ebx + 0x825c000]
 807a5ed:      	imul	eax, eax, 0x2ba25c
 807a5f3:      	add	eax, dword ptr [0x91005e0]
 807a5f9:      	lea	eax, [ecx + eax + 0x10e460]
 807a600:      	lea	edx, [eax + 0x12]
 807a603:      	mov	eax, dword ptr [eax + 0x12]
 807a606:      	mov	dword ptr [edi], eax
 807a608:      	mov	eax, dword ptr [edx + 0x4]
 807a60b:      	mov	dword ptr [edi + 0x4], eax
 807a60e:      	mov	eax, dword ptr [edx + 0x8]
 807a611:      	mov	dword ptr [edi + 0x8], eax
 807a614:      	mov	eax, dword ptr [edx + 0xc]
 807a617:      	mov	dword ptr [edi + 0xc], eax
 807a61a:      	mov	eax, dword ptr [edx + 0x10]
 807a61d:      	mov	dword ptr [edi + 0x10], eax
 807a620:      	mov	eax, dword ptr [edx + 0x14]
 807a623:      	mov	dword ptr [edi + 0x14], eax
 807a626:      	mov	eax, dword ptr [edx + 0x18]
 807a629:      	mov	edx, dword ptr [0x91005e0]
 807a62f:      	mov	dword ptr [edi + 0x18], eax
 807a632:      	movzx	eax, byte ptr [ebx + 0x825c000]
 807a639:      	imul	eax, eax, 0x2ba25c
 807a63f:      	lea	eax, [ecx + eax]
 807a642:      	movzx	eax, byte ptr [eax + edx + 0x10e8db]
 807a64a:      	mov	dword ptr [edi + 0x20], eax
 807a64d:      	movzx	eax, byte ptr [ebx + 0x825c000]
 807a654:      	imul	eax, eax, 0x2ba25c
 807a65a:      	lea	eax, [ecx + eax]
 807a65d:      	movzx	eax, byte ptr [eax + edx + 0x10e8dc]
 807a665:      	mov	dword ptr [edi + 0x24], eax
 807a668:      	movzx	eax, byte ptr [ebx + 0x825c000]
 807a66f:      	imul	eax, eax, 0x2ba25c
 807a675:      	add	ecx, eax
 807a677:      	mov	eax, dword ptr [ecx + edx + 0x10e8d4]
 807a67e:      	movzx	eax, word ptr [eax + 0x25b110]
 807a685:      	mov	word ptr [edi + 0x28], ax
 807a689:      	mov	eax, 0x1
 807a68e:      	mov	byte ptr [edi + 0x2a], 0x2
 807a692:      	jmp	0x807a4a6 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x46>
 807a697:      	imul	ecx, eax, 0x1da90
 807a69d:      	movzx	ebx, dl
 807a6a0:      	movzx	eax, byte ptr [ebp - 0xd]
 807a6a4:      	imul	ebx, ebx, 0x554
 807a6aa:      	lea	eax, [eax + 2*eax]
 807a6ad:      	lea	eax, [ebx + 4*eax]
 807a6b0:      	add	eax, ecx
 807a6b2:      	add	eax, dword ptr [0x91005dc]
 807a6b8:      	lea	esi, [ebx + ecx]
 807a6bb:      	movzx	eax, byte ptr [eax + 0x336]
 807a6c2:      	mov	byte ptr [edi + 0x1c], al
 807a6c5:      	mov	eax, ecx
 807a6c7:      	add	eax, dword ptr [0x91005dc]
 807a6cd:      	lea	eax, [ebx + eax + 0x2c0]
 807a6d4:      	lea	edx, [eax + 0x22]
 807a6d7:      	mov	eax, dword ptr [eax + 0x22]
 807a6da:      	mov	dword ptr [edi], eax
 807a6dc:      	mov	eax, dword ptr [edx + 0x4]
 807a6df:      	mov	dword ptr [edi + 0x4], eax
 807a6e2:      	mov	eax, dword ptr [edx + 0x8]
 807a6e5:      	mov	dword ptr [edi + 0x8], eax
 807a6e8:      	mov	eax, dword ptr [edx + 0xc]
 807a6eb:      	mov	dword ptr [edi + 0xc], eax
 807a6ee:      	mov	eax, dword ptr [edx + 0x10]
 807a6f1:      	mov	dword ptr [edi + 0x10], eax
 807a6f4:      	mov	eax, dword ptr [edx + 0x14]
 807a6f7:      	mov	dword ptr [edi + 0x14], eax
 807a6fa:      	mov	eax, dword ptr [edx + 0x18]
 807a6fd:      	mov	dword ptr [edi + 0x18], eax
 807a700:      	mov	eax, dword ptr [0x91005dc]
 807a705:      	lea	edx, [esi + eax + 0x720]
 807a70c:      	movzx	eax, byte ptr [edx + 0x11]
 807a710:      	mov	dword ptr [edi + 0x20], eax
 807a713:      	movzx	eax, byte ptr [edx + 0x12]
 807a717:      	mov	edx, dword ptr [0x91005dc]
 807a71d:      	mov	dword ptr [edi + 0x24], eax
 807a720:      	movzx	eax, byte ptr [ecx + edx + 0x8]
 807a725:      	mov	byte ptr [edi + 0x2e], al
 807a728:      	mov	eax, dword ptr [0x91005dc]
 807a72d:      	movzx	eax, word ptr [ecx + eax + 0x88]
 807a735:      	add	ecx, dword ptr [0x91005dc]
 807a73b:      	mov	word ptr [edi + 0x28], ax
 807a73f:      	lea	ebx, [ebx + ecx + 0x65a]
 807a746:      	lea	eax, [edi + 0x32]
 807a749:      	mov	dword ptr [esp + 0x8], 0x52
 807a751:      	mov	dword ptr [esp + 0x4], ebx
 807a755:      	mov	dword ptr [esp], eax
 807a758:      	call	0x804cac8 <memcpy@plt>
 807a75d:      	add	esi, dword ptr [0x91005dc]
 807a763:      	movzx	eax, word ptr [esi + 0x2b2]
 807a76a:      	mov	byte ptr [edi + 0x2a], 0x2
 807a76e:      	mov	word ptr [edi + 0x30], ax
 807a772:      	mov	eax, 0x1
 807a777:      	jmp	0x807a4a6 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)+0x46>
 807a77c:      	lea	esi, [esi + eiz]

