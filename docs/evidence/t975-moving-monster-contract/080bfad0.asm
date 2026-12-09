080bfad0 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)>:
 80bfad0:      	push	ebp
 80bfad1:      	mov	ebp, esp
 80bfad3:      	push	edi
 80bfad4:      	push	esi
 80bfad5:      	push	ebx
 80bfad6:      	sub	esp, 0x18
 80bfad9:      	mov	edx, dword ptr [ebp + 0x14]
 80bfadc:      	mov	eax, dword ptr [ebp + 0xc]
 80bfadf:      	movzx	ebx, byte ptr [ebp + 0x18]
 80bfae3:      	mov	dword ptr [ebp - 0x24], edx
 80bfae6:      	movzx	ecx, byte ptr [ebp - 0x24]
 80bfaea:      	mov	edx, eax
 80bfaec:      	mov	dword ptr [ebp - 0x1c], eax
 80bfaef:      	movzx	eax, byte ptr [ebp + 0x10]
 80bfaf3:      	cmp	dl, cl
 80bfaf5:      	mov	byte ptr [ebp - 0x1d], al
 80bfaf8:      	je	0x80bfc60 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x190>
 80bfafe:      	movzx	eax, dl
 80bfb01:      	movzx	edi, cl
 80bfb04:      	sub	edi, eax
 80bfb06:      	movzx	eax, byte ptr [ebp - 0x1d]
 80bfb0a:      	movzx	esi, bl
 80bfb0d:      	sub	esi, eax
 80bfb0f:      	movzx	eax, byte ptr [ebp - 0x1c]
 80bfb13:      	cmp	dl, cl
 80bfb15:      	mov	byte ptr [ebp - 0x15], al
 80bfb18:      	ja	0x80bfbbe <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0xee>
 80bfb1e:      	movzx	eax, byte ptr [ebp - 0x1d]
 80bfb22:      	cmp	al, bl
 80bfb24:      	ja	0x80bfbd3 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x103>
 80bfb2a:      	cmp	edi, esi
 80bfb2c:      	jg	0x80bfbdf <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x10f>
 80bfb32:      	push	edi
 80bfb33:      	fild	dword ptr [esp]
 80bfb36:      	mov	dword ptr [esp], esi
 80bfb39:      	fild	dword ptr [esp]
 80bfb3c:      	add	esp, 0x4
 80bfb3f:      	test	esi, esi
 80bfb41:      	fdivp	st(1), st
 80bfb43:      	js	0x80bfbaf <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0xdf>
 80bfb45:      	fnstcw	word ptr [ebp - 0xe]
 80bfb48:      	movzx	cx, al
 80bfb4c:      	movzx	di, byte ptr [ebp - 0x15]
 80bfb51:      	xor	ebx, ebx
 80bfb53:      	movzx	eax, word ptr [ebp - 0xe]
 80bfb57:      	mov	ah, 0xc
 80bfb59:      	mov	word ptr [ebp - 0x10], ax
 80bfb5d:      	lea	esi, [esi]
 80bfb60:      	push	ebx
 80bfb61:      	fild	dword ptr [esp]
 80bfb64:      	add	esp, 0x4
 80bfb67:      	fmul	st, st(1)
 80bfb69:      	fldcw	word ptr [ebp - 0x10]
 80bfb6c:      	fistp	dword ptr [ebp - 0x14]
 80bfb6f:      	fldcw	word ptr [ebp - 0xe]
 80bfb72:      	mov	eax, dword ptr [ebp - 0x14]
 80bfb75:      	add	eax, edi
 80bfb77:      	cmp	ax, 0xff
 80bfb7b:      	ja	0x80bfba5 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0xd5>
 80bfb7d:      	cmp	cx, 0xff
 80bfb82:      	ja	0x80bfba5 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0xd5>
 80bfb84:      	movzx	eax, ax
 80bfb87:      	movzx	edx, cx
 80bfb8a:      	lea	eax, [eax + 2*eax]
 80bfb8d:      	shl	eax, 0xa
 80bfb90:      	lea	edx, [edx + 2*edx]
 80bfb93:      	lea	edx, [eax + 4*edx]
 80bfb96:      	mov	eax, dword ptr [ebp + 0x8]
 80bfb99:      	cmp	word ptr [edx + eax + 0x1a], 0x1
 80bfb9f:      	je	0x80bfc8f <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x1bf>
 80bfba5:      	add	ebx, 0x1
 80bfba8:      	add	ecx, 0x1
 80bfbab:      	cmp	esi, ebx
 80bfbad:      	jge	0x80bfb60 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x90>
 80bfbaf:      	fstp	st(0)
 80bfbb1:      	mov	eax, 0x1
 80bfbb6:      	add	esp, 0x18
 80bfbb9:      	pop	ebx
 80bfbba:      	pop	esi
 80bfbbb:      	pop	edi
 80bfbbc:      	pop	ebp
 80bfbbd:      	ret
 80bfbbe:      	movzx	eax, byte ptr [ebp - 0x1d]
 80bfbc2:      	neg	edi
 80bfbc4:      	movzx	edx, byte ptr [ebp - 0x24]
 80bfbc8:      	cmp	al, bl
 80bfbca:      	mov	byte ptr [ebp - 0x15], dl
 80bfbcd:      	jbe	0x80bfb2a <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x5a>
 80bfbd3:      	neg	esi
 80bfbd5:      	mov	eax, ebx
 80bfbd7:      	cmp	edi, esi
 80bfbd9:      	jle	0x80bfb32 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x62>
 80bfbdf:      	push	esi
 80bfbe0:      	fild	dword ptr [esp]
 80bfbe3:      	mov	dword ptr [esp], edi
 80bfbe6:      	fild	dword ptr [esp]
 80bfbe9:      	add	esp, 0x4
 80bfbec:      	test	edi, edi
 80bfbee:      	fdivp	st(1), st
 80bfbf0:      	js	0x80bfbaf <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0xdf>
 80bfbf2:      	fnstcw	word ptr [ebp - 0xe]
 80bfbf5:      	movzx	si, al
 80bfbf9:      	movzx	cx, byte ptr [ebp - 0x15]
 80bfbfe:      	xor	ebx, ebx
 80bfc00:      	movzx	eax, word ptr [ebp - 0xe]
 80bfc04:      	mov	ah, 0xc
 80bfc06:      	mov	word ptr [ebp - 0x10], ax
 80bfc0a:      	lea	esi, [esi]
 80bfc10:      	push	ebx
 80bfc11:      	fild	dword ptr [esp]
 80bfc14:      	add	esp, 0x4
 80bfc17:      	fmul	st, st(1)
 80bfc19:      	fldcw	word ptr [ebp - 0x10]
 80bfc1c:      	fistp	dword ptr [ebp - 0x14]
 80bfc1f:      	fldcw	word ptr [ebp - 0xe]
 80bfc22:      	mov	eax, dword ptr [ebp - 0x14]
 80bfc25:      	add	eax, esi
 80bfc27:      	cmp	cx, 0xff
 80bfc2c:      	ja	0x80bfc51 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x181>
 80bfc2e:      	cmp	ax, 0xff
 80bfc32:      	ja	0x80bfc51 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x181>
 80bfc34:      	movzx	edx, ax
 80bfc37:      	movzx	eax, cx
 80bfc3a:      	lea	eax, [eax + 2*eax]
 80bfc3d:      	shl	eax, 0xa
 80bfc40:      	lea	edx, [edx + 2*edx]
 80bfc43:      	lea	edx, [eax + 4*edx]
 80bfc46:      	mov	eax, dword ptr [ebp + 0x8]
 80bfc49:      	cmp	word ptr [edx + eax + 0x1a], 0x1
 80bfc4f:      	je	0x80bfc8f <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x1bf>
 80bfc51:      	add	ebx, 0x1
 80bfc54:      	add	ecx, 0x1
 80bfc57:      	cmp	edi, ebx
 80bfc59:      	jge	0x80bfc10 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x140>
 80bfc5b:      	jmp	0x80bfbaf <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0xdf>
 80bfc60:      	cmp	al, bl
 80bfc62:      	jne	0x80bfafe <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0x2e>
 80bfc68:      	movzx	eax, byte ptr [ebp - 0x1d]
 80bfc6c:      	movzx	edx, dl
 80bfc6f:      	lea	edx, [edx + 2*edx]
 80bfc72:      	shl	edx, 0xa
 80bfc75:      	lea	eax, [eax + 2*eax]
 80bfc78:      	lea	eax, [edx + 4*eax]
 80bfc7b:      	mov	edx, dword ptr [ebp + 0x8]
 80bfc7e:      	cmp	word ptr [eax + edx + 0x1a], 0x1
 80bfc84:      	setne	al
 80bfc87:      	movzx	eax, al
 80bfc8a:      	jmp	0x80bfbb6 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)+0xe6>
 80bfc8f:      	fstp	st(0)
 80bfc91:      	add	esp, 0x18
 80bfc94:      	xor	eax, eax
 80bfc96:      	pop	ebx
 80bfc97:      	pop	esi
 80bfc98:      	pop	edi
 80bfc99:      	pop	ebp
 80bfc9a:      	ret
 80bfc9b:      	nop
 80bfc9c:      	lea	esi, [esi + eiz]

