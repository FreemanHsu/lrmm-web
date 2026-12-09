
# bulk-handler 0x80df8b0..0x80df950
080df8b0 <HZC_Request_Npc_Revive_Core_All(unsigned short, XPACKET*)>:
 80df8b0:      	push	ebp
 80df8b1:      	mov	ebp, esp
 80df8b3:      	push	edi
 80df8b4:      	push	esi
 80df8b5:      	push	ebx
 80df8b6:      	sub	esp, 0x1c
 80df8b9:      	mov	eax, dword ptr [ebp + 0xc]
 80df8bc:      	movzx	ebx, word ptr [ebp + 0x8]
 80df8c0:      	mov	dword ptr [esp], eax
 80df8c3:      	call	0x80cc7f0 <XPACKET::ExtractByte()>
 80df8c8:      	cmp	al, 0x3f
 80df8ca:      	ja	0x80df921 <HZC_Request_Npc_Revive_Core_All(unsigned short, XPACKET*)+0x71>
 80df8cc:      	movzx	eax, al
 80df8cf:      	movzx	ebx, bx
 80df8d2:      	imul	eax, eax, 0xf4
 80df8d8:      	mov	dword ptr [ebp - 0x10], ebx
 80df8db:      	imul	edi, ebx, 0x1da90
 80df8e1:      	xor	ebx, ebx
 80df8e3:      	lea	esi, [eax + 0x257410]
 80df8e9:      	lea	esi, [esi + eiz]
 80df8f0:      	mov	dword ptr [esp + 0x8], ebx
 80df8f4:      	mov	eax, dword ptr [ebp - 0x10]
 80df8f7:      	add	ebx, 0x1
 80df8fa:      	mov	dword ptr [esp + 0x4], eax
 80df8fe:      	mov	eax, dword ptr [0x91005dc]
 80df903:      	mov	eax, dword ptr [eax + edi + 0x1da6c]
 80df90a:      	add	eax, esi
 80df90c:      	mov	dword ptr [esp], eax
 80df90f:      	call	0x80c95e0 <XNPC::ReviveCore(unsigned short, unsigned char)>
 80df914:      	cmp	ebx, 0x14
 80df917:      	jne	0x80df8f0 <HZC_Request_Npc_Revive_Core_All(unsigned short, XPACKET*)+0x40>
 80df919:      	add	esp, 0x1c
 80df91c:      	pop	ebx
 80df91d:      	pop	esi
 80df91e:      	pop	edi
 80df91f:      	pop	ebp
 80df920:      	ret
 80df921:      	movzx	eax, bx
 80df924:      	mov	dword ptr [esp + 0xc], 0x7
 80df92c:      	mov	dword ptr [esp + 0x8], 0x7
 80df934:      	mov	dword ptr [esp + 0x4], 0x1
 80df93c:      	mov	dword ptr [esp], eax
 80df93f:      	call	0x80e49a0 <Make_ZC_Disconnect(unsigned short, unsigned char, unsigned char, unsigned char)>
 80df944:      	add	esp, 0x1c
 80df947:      	pop	ebx
 80df948:      	pop	esi
 80df949:      	pop	edi
 80df94a:      	pop	ebp
 80df94b:      	ret
 80df94c:      	lea	esi, [esi + eiz]

# shared-revive-core 0x80c95e0..0x80c96d8
080c95e0 <XNPC::ReviveCore(unsigned short, unsigned char)>:
 80c95e0:      	push	ebp
 80c95e1:      	mov	ebp, esp
 80c95e3:      	sub	esp, 0x38
 80c95e6:      	mov	dword ptr [ebp - 0xc], ebx
 80c95e9:      	movzx	ebx, word ptr [ebp + 0xc]
 80c95ed:      	mov	dword ptr [ebp - 0x4], edi
 80c95f0:      	mov	edi, dword ptr [ebp + 0x8]
 80c95f3:      	mov	dword ptr [ebp - 0x8], esi
 80c95f6:      	movzx	esi, byte ptr [ebp + 0x10]
 80c95fa:      	mov	dword ptr [esp + 0x4], 0x4
 80c9602:      	mov	dword ptr [esp + 0x8], ebx
 80c9606:      	mov	dword ptr [esp], edi
 80c9609:      	call	0x80c9310 <XNPC::SendCheckValidNpc(unsigned char, unsigned short)>
 80c960e:      	test	al, al
 80c9610:      	jne	0x80c9643 <XNPC::ReviveCore(unsigned short, unsigned char)+0x63>
 80c9612:      	imul	eax, ebx, 0x1da90
 80c9618:      	and	esi, 0xff
 80c961e:      	add	eax, dword ptr [0x91005dc]
 80c9624:      	lea	ebx, [eax + 0x6c]
 80c9627:      	imul	eax, esi, 0x4ac
 80c962d:      	add	eax, ebx
 80c962f:      	cmp	byte ptr [eax + 0x1214], 0x0
 80c9636:      	je	0x80c9643 <XNPC::ReviveCore(unsigned short, unsigned char)+0x63>
 80c9638:      	add	eax, 0x1230
 80c963d:      	cmp	byte ptr [eax + 0xe], 0x1
 80c9641:      	je	0x80c9650 <XNPC::ReviveCore(unsigned short, unsigned char)+0x70>
 80c9643:      	mov	ebx, dword ptr [ebp - 0xc]
 80c9646:      	mov	esi, dword ptr [ebp - 0x8]
 80c9649:      	mov	edi, dword ptr [ebp - 0x4]
 80c964c:      	mov	esp, ebp
 80c964e:      	pop	ebp
 80c964f:      	ret
 80c9650:      	mov	dword ptr [esp + 0x4], 0x40200000
 80c9658:      	movzx	eax, word ptr [eax + 0x12]
 80c965c:      	push	eax
 80c965d:      	fild	dword ptr [esp]
 80c9660:      	add	esp, 0x4
 80c9663:      	fstp	dword ptr [esp]
 80c9666:      	call	0x804d138 <powf@plt>
 80c966b:      	fnstcw	word ptr [ebp - 0x12]
 80c966e:      	movzx	eax, word ptr [ebp - 0x12]
 80c9672:      	mov	ah, 0xc
 80c9674:      	mov	word ptr [ebp - 0x14], ax
 80c9678:      	fldcw	word ptr [ebp - 0x14]
 80c967b:      	fistp	qword ptr [ebp - 0x28]
 80c967e:      	fldcw	word ptr [ebp - 0x12]
 80c9681:      	mov	eax, dword ptr [ebp - 0x28]
 80c9684:      	mov	dword ptr [esp + 0x4], eax
 80c9688:      	mov	eax, dword ptr [edi + 0x30]
 80c968b:      	mov	dword ptr [esp], eax
 80c968e:      	call	0x80cdb70 <X_ZONE::GetCurTaxPrice(unsigned int)>
 80c9693:      	mov	ecx, dword ptr [ebx + 0x28]
 80c9696:      	cmp	eax, ecx
 80c9698:      	ja	0x80c9643 <XNPC::ReviveCore(unsigned short, unsigned char)+0x63>
 80c969a:      	sub	ecx, eax
 80c969c:      	mov	dword ptr [esp + 0x4], ecx
 80c96a0:      	mov	dword ptr [esp], ebx
 80c96a3:      	call	0x809c6b0 <XHERO::SetAsyncGold(unsigned int)>
 80c96a8:      	mov	dword ptr [esp + 0x4], esi
 80c96ac:      	mov	dword ptr [esp], ebx
 80c96af:      	call	0x809c2c0 <XHERO::ReviveCore(unsigned char)>
 80c96b4:      	mov	eax, dword ptr [ebp - 0x28]
 80c96b7:      	mov	dword ptr [ebp + 0x10], 0x1
 80c96be:      	mov	ebx, dword ptr [ebp - 0xc]
 80c96c1:      	mov	esi, dword ptr [ebp - 0x8]
 80c96c4:      	mov	dword ptr [ebp + 0xc], eax
 80c96c7:      	mov	eax, dword ptr [edi + 0x30]
 80c96ca:      	mov	edi, dword ptr [ebp - 0x4]
 80c96cd:      	mov	dword ptr [ebp + 0x8], eax
 80c96d0:      	mov	esp, ebp
 80c96d2:      	pop	ebp
 80c96d3:      	jmp	0x80d0100 <X_ZONE::AddGuildTax(unsigned int, unsigned int)>

# BE-per-pet 0x809c6b0..0x809c711
0809c6b0 <XHERO::SetAsyncGold(unsigned int)>:
 809c6b0:      	push	ebp
 809c6b1:      	mov	ebp, esp
 809c6b3:      	push	ebx
 809c6b4:      	sub	esp, 0x14
 809c6b7:      	mov	ebx, dword ptr [ebp + 0x8]
 809c6ba:      	mov	eax, dword ptr [ebp + 0xc]
 809c6bd:      	mov	dword ptr [ebx + 0x28], eax
 809c6c0:      	mov	dword ptr [esp], 0x82509c0
 809c6c7:      	call	0x80cc790 <XPACKET::Clean()>
 809c6cc:      	mov	dword ptr [esp + 0x4], 0xbe
 809c6d4:      	mov	dword ptr [esp], 0x82509c0
 809c6db:      	call	0x80cc7d0 <XPACKET::AddByte(unsigned char)>
 809c6e0:      	mov	eax, dword ptr [ebx + 0x28]
 809c6e3:      	mov	dword ptr [esp], 0x82509c0
 809c6ea:      	mov	dword ptr [esp + 0x4], eax
 809c6ee:      	call	0x80cd440 <XPACKET::AddDWord(unsigned int)>
 809c6f3:      	mov	dword ptr [ebp + 0xc], 0x82509c0
 809c6fa:      	mov	eax, dword ptr [ebx + 0x1aed0]
 809c700:      	movzx	eax, word ptr [eax + 0x2]
 809c704:      	mov	dword ptr [ebp + 0x8], eax
 809c707:      	add	esp, 0x14
 809c70a:      	pop	ebx
 809c70b:      	pop	ebp
 809c70c:      	jmp	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>

# shared-tax 0x80cdb70..0x80cdbc0
080cdb70 <X_ZONE::GetCurTaxPrice(unsigned int)>:
 80cdb70:      	push	ebp
 80cdb71:      	mov	ebp, esp
 80cdb73:      	sub	esp, 0x18
 80cdb76:      	mov	eax, dword ptr [ebp + 0x8]
 80cdb79:      	mov	edx, dword ptr [ebp + 0xc]
 80cdb7c:      	fld	dword ptr [eax + 0x2ba248]
 80cdb82:      	fld1
 80cdb84:      	fxch	st(1)
 80cdb86:      	fucom	st(1)
 80cdb88:      	fnstsw	ax
 80cdb8a:      	fstp	st(1)
 80cdb8c:      	sahf
 80cdb8d:      	jne	0x80cdba0 <X_ZONE::GetCurTaxPrice(unsigned int)+0x30>
 80cdb8f:      	jp	0x80cdba0 <X_ZONE::GetCurTaxPrice(unsigned int)+0x30>
 80cdb91:      	fstp	st(0)
 80cdb93:      	leave
 80cdb94:      	mov	eax, edx
 80cdb96:      	xor	edx, edx
 80cdb98:      	ret
 80cdb99:      	lea	esi, [esi + eiz]
 80cdba0:      	mov	eax, edx
 80cdba2:      	xor	edx, edx
 80cdba4:      	push	edx
 80cdba5:      	push	eax
 80cdba6:      	fild	qword ptr [esp]
 80cdba9:      	add	esp, 0x8
 80cdbac:      	fmulp	st(1), st
 80cdbae:      	fld	dword ptr [0x8127b84]
 80cdbb4:      	faddp	st(1), st
 80cdbb6:      	fstp	qword ptr [esp]
 80cdbb9:      	call	0x804cd68 <__fixunsdfdi@plt>
 80cdbbe:      	leave
 80cdbbf:      	ret
