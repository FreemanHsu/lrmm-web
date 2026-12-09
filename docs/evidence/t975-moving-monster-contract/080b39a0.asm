080b39a0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)>:
 80b39a0:      	push	ebp
 80b39a1:      	mov	ebp, esp
 80b39a3:      	push	edi
 80b39a4:      	push	esi
 80b39a5:      	push	ebx
 80b39a6:      	sub	esp, 0x4c
 80b39a9:      	mov	eax, dword ptr [ebp + 0x8]
 80b39ac:      	mov	dword ptr [ebp - 0x1c], 0x0
 80b39b3:      	mov	ecx, dword ptr [ebp + 0x8]
 80b39b6:      	mov	dword ptr [ebp - 0x14], 0x0
 80b39bd:      	movzx	esi, byte ptr [ebp + 0x10]
 80b39c1:      	mov	dword ptr [ebp - 0x18], 0x0
 80b39c8:      	movzx	ebx, byte ptr [ebp + 0xc]
 80b39cc:      	mov	dword ptr [ebp - 0x28], 0x0
 80b39d3:      	movzx	edi, word ptr [ebp + 0x14]
 80b39d7:      	mov	dword ptr [ebp - 0x24], 0x0
 80b39de:      	mov	dword ptr [ebp - 0x20], 0x0
 80b39e5:      	mov	edx, dword ptr [eax + 0x1aed0]
 80b39eb:      	movzx	eax, word ptr [edx + 0x2]
 80b39ef:      	mov	byte ptr [ebp - 0x19], 0x1
 80b39f3:      	mov	word ptr [ebp - 0x1c], ax
 80b39f7:      	mov	eax, dword ptr [edx + 0x4]
 80b39fa:      	mov	dword ptr [ebp - 0x18], eax
 80b39fd:      	movzx	eax, byte ptr [edx + 0x8]
 80b3a01:      	mov	byte ptr [ebp - 0x14], al
 80b3a04:      	movzx	eax, word ptr [ecx + 0x1c]
 80b3a08:      	mov	byte ptr [ebp - 0x1a], 0x3
 80b3a0c:      	mov	word ptr [ebp - 0x12], ax
 80b3a10:      	mov	eax, esi
 80b3a12:      	cmp	al, 0x3
 80b3a14:      	je	0x80b3b53 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x1b3>
 80b3a1a:      	mov	ecx, esi
 80b3a1c:      	cmp	cl, 0x4
 80b3a1f:      	je	0x80b3bd5 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x235>
 80b3a25:      	mov	ecx, esi
 80b3a27:      	cmp	cl, 0x2
 80b3a2a:      	jbe	0x80b3ae8 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x148>
 80b3a30:      	mov	eax, dword ptr [ebp - 0x28]
 80b3a33:      	movzx	ebx, bl
 80b3a36:      	mov	dword ptr [esp + 0x24], 0x0
 80b3a3e:      	mov	dword ptr [esp + 0x4], ebx
 80b3a42:      	mov	dword ptr [esp + 0x18], eax
 80b3a46:      	mov	eax, dword ptr [ebp - 0x24]
 80b3a49:      	mov	dword ptr [esp + 0x1c], eax
 80b3a4d:      	mov	eax, dword ptr [ebp - 0x20]
 80b3a50:      	mov	dword ptr [esp + 0x20], eax
 80b3a54:      	mov	eax, dword ptr [ebp - 0x1c]
 80b3a57:      	mov	dword ptr [esp + 0xc], eax
 80b3a5b:      	mov	eax, dword ptr [ebp - 0x18]
 80b3a5e:      	mov	dword ptr [esp + 0x10], eax
 80b3a62:      	mov	eax, dword ptr [ebp - 0x14]
 80b3a65:      	mov	dword ptr [esp + 0x14], eax
 80b3a69:      	lea	eax, [ebp - 0xe]
 80b3a6c:      	mov	dword ptr [esp + 0x8], eax
 80b3a70:      	mov	eax, dword ptr [0x825aec0]
 80b3a75:      	mov	dword ptr [esp], eax
 80b3a78:      	call	0x807bb70 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)>
 80b3a7d:      	cmp	al, 0x1
 80b3a7f:      	mov	edx, eax
 80b3a81:      	je	0x80b3c27 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x287>
 80b3a87:      	movzx	eax, word ptr [ebp - 0xe]
 80b3a8b:      	mov	dword ptr [esp + 0x14], ebx
 80b3a8f:      	mov	dword ptr [esp + 0x4], 0x3
 80b3a97:      	mov	dword ptr [esp], 0x82509c0
 80b3a9e:      	mov	dword ptr [esp + 0x18], eax
 80b3aa2:      	movzx	eax, dl
 80b3aa5:      	mov	edx, esi
 80b3aa7:      	mov	dword ptr [esp + 0x10], eax
 80b3aab:      	movzx	eax, di
 80b3aae:      	mov	dword ptr [esp + 0xc], eax
 80b3ab2:      	movzx	eax, dl
 80b3ab5:      	mov	dword ptr [esp + 0x8], eax
 80b3ab9:      	call	0x80ce400 <MakeAlarmUseSkillPacket(XPACKET*, unsigned char, unsigned char, unsigned short, unsigned char, unsigned short, unsigned short)>
 80b3abe:      	mov	ecx, dword ptr [ebp + 0x8]
 80b3ac1:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b3ac9:      	mov	eax, dword ptr [ecx + 0x1aed0]
 80b3acf:      	movzx	eax, word ptr [eax + 0x2]
 80b3ad3:      	mov	dword ptr [esp], eax
 80b3ad6:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 80b3adb:      	nop
 80b3adc:      	lea	esi, [esi + eiz]
 80b3ae0:      	add	esp, 0x4c
 80b3ae3:      	pop	ebx
 80b3ae4:      	pop	esi
 80b3ae5:      	pop	edi
 80b3ae6:      	pop	ebp
 80b3ae7:      	ret
 80b3ae8:      	movzx	eax, di
 80b3aeb:      	cmp	eax, dword ptr [0x9100424]
 80b3af1:      	jge	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3af3:      	imul	edx, eax, 0x1da90
 80b3af9:      	movzx	eax, cl
 80b3afc:      	imul	eax, eax, 0x554
 80b3b02:      	add	edx, dword ptr [0x91005dc]
 80b3b08:      	mov	dword ptr [ebp - 0x30], eax
 80b3b0b:      	add	eax, edx
 80b3b0d:      	cmp	byte ptr [eax + 0x284], 0x0
 80b3b14:      	je	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b16:      	cmp	byte ptr [eax + 0x2ae], 0x1
 80b3b1d:      	je	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b1f:      	mov	eax, dword ptr [ebp + 0x8]
 80b3b22:      	movzx	ecx, word ptr [edx + 0x88]
 80b3b29:      	cmp	cx, word ptr [eax + 0x1c]
 80b3b2d:      	jne	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b2f:      	cmp	byte ptr [edx + 0x1], 0x4
 80b3b33:      	jne	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b35:      	mov	ecx, dword ptr [ebp - 0x30]
 80b3b38:      	lea	eax, [ebp - 0x28]
 80b3b3b:      	mov	dword ptr [esp + 0x4], eax
 80b3b3f:      	lea	eax, [ecx + edx + 0x280]
 80b3b46:      	mov	dword ptr [esp], eax
 80b3b49:      	call	0x8091ff0 <XBATTLE_HENCH::GetCreatureBaseInfo(st_CreatureBaseInfo*)>
 80b3b4e:      	jmp	0x80b3a30 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x90>
 80b3b53:      	movzx	eax, di
 80b3b56:      	cmp	eax, dword ptr [0x9100424]
 80b3b5c:      	jge	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b5e:      	imul	edx, eax, 0x1da90
 80b3b64:      	add	edx, dword ptr [0x91005dc]
 80b3b6a:      	cmp	byte ptr [edx + 0x6c], 0x0
 80b3b6e:      	je	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b74:      	cmp	byte ptr [edx + 0x1af43], 0x1
 80b3b7b:      	je	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b81:      	movzx	eax, word ptr [edx + 0x88]
 80b3b88:      	cmp	ax, word ptr [ecx + 0x1c]
 80b3b8c:      	jne	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b92:      	cmp	byte ptr [edx + 0x1], 0x4
 80b3b96:      	jne	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3b9c:      	lea	ecx, [edx + 0x6c]
 80b3b9f:      	mov	eax, dword ptr [ecx + 0x1aed0]
 80b3ba5:      	movzx	eax, word ptr [eax + 0x2]
 80b3ba9:      	mov	byte ptr [ebp - 0x25], 0x1
 80b3bad:      	mov	edx, dword ptr [ecx + 0x1aed0]
 80b3bb3:      	mov	word ptr [ebp - 0x28], ax
 80b3bb7:      	mov	eax, dword ptr [edx + 0x4]
 80b3bba:      	mov	dword ptr [ebp - 0x24], eax
 80b3bbd:      	movzx	eax, byte ptr [edx + 0x8]
 80b3bc1:      	mov	byte ptr [ebp - 0x20], al
 80b3bc4:      	movzx	eax, word ptr [ecx + 0x1c]
 80b3bc8:      	mov	byte ptr [ebp - 0x26], 0x3
 80b3bcc:      	mov	word ptr [ebp - 0x1e], ax
 80b3bd0:      	jmp	0x80b3a30 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x90>
 80b3bd5:      	cmp	di, 0x3ff
 80b3bda:      	ja	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3be0:      	movzx	eax, di
 80b3be3:      	mov	ecx, dword ptr [edx + 0x1da6c]
 80b3be9:      	imul	eax, eax, 0x524
 80b3bef:      	lea	edx, [eax + ecx]
 80b3bf2:      	cmp	byte ptr [edx + 0x10e414], 0x0
 80b3bf9:      	je	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3bff:      	cmp	byte ptr [edx + 0x10e43e], 0x1
 80b3c06:      	je	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3c0c:      	lea	edx, [ebp - 0x28]
 80b3c0f:      	lea	eax, [eax + ecx + 0x10e410]
 80b3c16:      	mov	dword ptr [esp + 0x4], edx
 80b3c1a:      	mov	dword ptr [esp], eax
 80b3c1d:      	call	0x80c1040 <XMOB::GetCreatureBaseInfo(st_CreatureBaseInfo*)>
 80b3c22:      	jmp	0x80b3a30 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x90>
 80b3c27:      	imul	eax, ebx, 0x38
 80b3c2a:      	cmp	byte ptr [eax + 0x8257c48], 0x2
 80b3c31:      	jne	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3c37:      	movzx	ebx, di
 80b3c3a:      	imul	ebx, ebx, 0x1da90
 80b3c40:      	mov	eax, ebx
 80b3c42:      	add	eax, dword ptr [0x91005dc]
 80b3c48:      	add	eax, 0x6c
 80b3c4b:      	mov	dword ptr [esp], eax
 80b3c4e:      	call	0x80b1de0 <XHERO::Refresh()>
 80b3c53:      	add	ebx, dword ptr [0x91005dc]
 80b3c59:      	add	ebx, 0x6c
 80b3c5c:      	mov	dword ptr [esp], ebx
 80b3c5f:      	call	0x809de00 <XHERO::SendRefreshSTS()>
 80b3c64:      	jmp	0x80b3ae0 <XHERO::UseSkill(unsigned char, unsigned char, unsigned short)+0x140>
 80b3c69:      	nop
 80b3c6a:      	lea	esi, [esi]

