0807a7c0 <CSkillDriver::CheckSkillEnabledMap(unsigned short, unsigned char, unsigned char, unsigned short, _POINT, _POINT)>:
 807a7c0:      	push	ebp
 807a7c1:      	mov	ebp, esp
 807a7c3:      	sub	esp, 0x38
 807a7c6:      	movzx	ecx, word ptr [ebp + 0xc]
 807a7ca:      	mov	dword ptr [ebp - 0xc], ebx
 807a7cd:      	movzx	ebx, byte ptr [ebp + 0x10]
 807a7d1:      	mov	edx, dword ptr [ebp + 0x20]
 807a7d4:      	mov	dword ptr [ebp - 0x8], esi
 807a7d7:      	mov	eax, dword ptr [ebp + 0x1c]
 807a7da:      	mov	dword ptr [ebp - 0x4], edi
 807a7dd:      	mov	esi, dword ptr [ebp + 0x24]
 807a7e0:      	mov	edi, dword ptr [ebp + 0x28]
 807a7e3:      	cmp	bl, 0x3
 807a7e6:      	mov	word ptr [ebp - 0x16], cx
 807a7ea:      	movzx	ecx, word ptr [ebp + 0x18]
 807a7ee:      	mov	dword ptr [ebp - 0x14], edx
 807a7f1:      	mov	dword ptr [ebp - 0x10], eax
 807a7f4:      	mov	edx, edi
 807a7f6:      	mov	word ptr [ebp - 0x18], cx
 807a7fa:      	mov	ecx, esi
 807a7fc:      	je	0x807a820 <CSkillDriver::CheckSkillEnabledMap(unsigned short, unsigned char, unsigned char, unsigned short, _POINT, _POINT)+0x60>
 807a7fe:      	cmp	bl, 0x4
 807a801:      	je	0x807a867 <CSkillDriver::CheckSkillEnabledMap(unsigned short, unsigned char, unsigned char, unsigned short, _POINT, _POINT)+0xa7>
 807a803:      	cmp	bl, 0x2
 807a806:      	mov	eax, 0x1
 807a80b:      	jbe	0x807a820 <CSkillDriver::CheckSkillEnabledMap(unsigned short, unsigned char, unsigned char, unsigned short, _POINT, _POINT)+0x60>
 807a80d:      	mov	ebx, dword ptr [ebp - 0xc]
 807a810:      	mov	esi, dword ptr [ebp - 0x8]
 807a813:      	mov	edi, dword ptr [ebp - 0x4]
 807a816:      	mov	esp, ebp
 807a818:      	pop	ebp
 807a819:      	ret
 807a81a:      	lea	esi, [esi]
 807a820:      	movzx	eax, dl
 807a823:      	mov	edx, dword ptr [0x91005dc]
 807a829:      	mov	dword ptr [esp + 0x10], eax
 807a82d:      	movzx	eax, cl
 807a830:      	mov	dword ptr [esp + 0xc], eax
 807a834:      	movzx	eax, byte ptr [ebp - 0x14]
 807a838:      	mov	dword ptr [esp + 0x8], eax
 807a83c:      	movzx	eax, byte ptr [ebp - 0x10]
 807a840:      	mov	dword ptr [esp + 0x4], eax
 807a844:      	movzx	eax, word ptr [ebp - 0x16]
 807a848:      	imul	eax, eax, 0x1da90
 807a84e:      	mov	eax, dword ptr [eax + edx + 0x1da6c]
 807a855:      	mov	dword ptr [esp], eax
 807a858:      	call	0x80bfad0 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)>
 807a85d:      	test	al, al
 807a85f:      	setne	al
 807a862:      	movzx	eax, al
 807a865:      	jmp	0x807a80d <CSkillDriver::CheckSkillEnabledMap(unsigned short, unsigned char, unsigned char, unsigned short, _POINT, _POINT)+0x4d>
 807a867:      	movzx	eax, dl
 807a86a:      	mov	dword ptr [esp + 0x10], eax
 807a86e:      	movzx	eax, cl
 807a871:      	mov	dword ptr [esp + 0xc], eax
 807a875:      	movzx	eax, byte ptr [ebp - 0x14]
 807a879:      	mov	dword ptr [esp + 0x8], eax
 807a87d:      	movzx	eax, byte ptr [ebp - 0x10]
 807a881:      	mov	dword ptr [esp + 0x4], eax
 807a885:      	movzx	eax, word ptr [ebp - 0x18]
 807a889:      	movzx	eax, byte ptr [eax + 0x825c000]
 807a890:      	imul	eax, eax, 0x2ba25c
 807a896:      	add	eax, dword ptr [0x91005e0]
 807a89c:      	mov	dword ptr [esp], eax
 807a89f:      	call	0x80bfad0 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)>
 807a8a4:      	mov	eax, 0x1
 807a8a9:      	jmp	0x807a80d <CSkillDriver::CheckSkillEnabledMap(unsigned short, unsigned char, unsigned char, unsigned short, _POINT, _POINT)+0x4d>
 807a8ae:      	nop

