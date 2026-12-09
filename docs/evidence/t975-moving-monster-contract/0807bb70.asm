0807bb70 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)>:
 807bb70:      	push	ebp
 807bb71:      	mov	ebp, esp
 807bb73:      	push	edi
 807bb74:      	push	esi
 807bb75:      	push	ebx
 807bb76:      	sub	esp, 0x127c
 807bb7c:      	movzx	eax, word ptr [ebp + 0x1e]
 807bb80:      	movzx	ecx, byte ptr [ebp + 0x16]
 807bb84:      	mov	edx, dword ptr [ebp + 0x18]
 807bb87:      	mov	dword ptr [ebp - 0x3c], 0x0
 807bb8e:      	mov	word ptr [ebp - 0x1182], ax
 807bb95:      	movzx	eax, word ptr [ebp + 0x2a]
 807bb99:      	mov	byte ptr [ebp - 0x1179], cl
 807bb9f:      	movzx	ecx, byte ptr [ebp + 0x28]
 807bba3:      	mov	dword ptr [ebp - 0x1180], edx
 807bba9:      	movzx	edx, word ptr [ebp + 0x14]
 807bbad:      	mov	dword ptr [ebp - 0x38], 0x0
 807bbb4:      	mov	word ptr [ebp - 0x1178], ax
 807bbbb:      	mov	eax, dword ptr [ebp + 0x24]
 807bbbe:      	mov	byte ptr [ebp - 0x1175], cl
 807bbc4:      	movzx	ecx, byte ptr [ebp + 0x22]
 807bbc8:      	mov	dword ptr [ebp - 0x34], 0x0
 807bbcf:      	mov	ebx, edx
 807bbd1:      	mov	dword ptr [ebp - 0x30], 0x0
 807bbd8:      	mov	dword ptr [ebp - 0x1174], eax
 807bbde:      	movzx	eax, word ptr [ebp + 0x20]
 807bbe2:      	mov	byte ptr [ebp - 0x116d], cl
 807bbe8:      	lea	ecx, [ebp - 0x24]
 807bbeb:      	mov	dword ptr [ebp - 0x11d0], ecx
 807bbf1:      	mov	dword ptr [ebp - 0x24], ecx
 807bbf4:      	mov	word ptr [ebp - 0x116c], ax
 807bbfb:      	movzx	eax, byte ptr [ebp + 0xc]
 807bbff:      	mov	dword ptr [ebp - 0x20], ecx
 807bc02:      	mov	word ptr [ebp - 0x10], 0x0
 807bc08:      	mov	word ptr [ebp - 0x12], 0x0
 807bc0e:      	mov	dword ptr [ebp - 0x11c4], eax
 807bc14:      	imul	eax, eax, 0x38
 807bc17:      	lea	edi, [eax + 0x8257c20]
 807bc1d:      	movzx	ecx, byte ptr [edi + 0x27]
 807bc21:      	mov	byte ptr [ebp - 0x11a3], cl
 807bc27:      	movzx	eax, byte ptr [edi + 0x29]
 807bc2b:      	mov	byte ptr [ebp - 0x11a2], al
 807bc31:      	movzx	ecx, byte ptr [edi + 0x2a]
 807bc35:      	movzx	eax, byte ptr [ebp + 0x1c]
 807bc39:      	mov	dword ptr [ebp - 0x11b8], edx
 807bc3f:      	mov	byte ptr [ebp - 0x11a1], cl
 807bc45:      	movzx	ecx, byte ptr [ebp - 0x1179]
 807bc4c:      	mov	dword ptr [ebp - 0x11c0], eax
 807bc52:      	mov	edx, eax
 807bc54:      	cmp	cl, 0x3
 807bc57:      	mov	dword ptr [ebp - 0x11bc], ecx
 807bc5d:      	mov	byte ptr [ebp - 0x1197], cl
 807bc63:      	je	0x807bcd5 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x165>
 807bc65:      	cmp	byte ptr [ebp - 0x1197], 0x4
 807bc6c:      	je	0x807bd7e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x20e>
 807bc72:      	cmp	byte ptr [ebp - 0x1197], 0x2
 807bc79:      	jbe	0x807bcd5 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x165>
 807bc7b:      	call	0x804d108 <pthread_self@plt>
 807bc80:      	mov	edx, dword ptr [ebp - 0x11b8]
 807bc86:      	mov	dword ptr [esp + 0x8], 0x812b854
 807bc8e:      	mov	dword ptr [esp], 0x825b000
 807bc95:      	mov	dword ptr [esp + 0xc], edx
 807bc99:      	mov	dword ptr [esp + 0x4], eax
 807bc9d:      	call	0x8069c30 <CLogManager::addLogOnTime(int, char const*, ...)>
 807bca2:      	mov	esi, 0xff
 807bca7:      	mov	eax, dword ptr [ebp - 0x24]
 807bcaa:      	cmp	dword ptr [ebp - 0x11d0], eax
 807bcb0:      	jne	0x807bcb6 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x146>
 807bcb2:      	jmp	0x807bcc8 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x158>
 807bcb4:      	mov	eax, ebx
 807bcb6:      	mov	ebx, dword ptr [eax]
 807bcb8:      	mov	dword ptr [esp], eax
 807bcbb:      	call	0x804c628 <_ZdlPv@plt>
 807bcc0:      	cmp	ebx, dword ptr [ebp - 0x11d0]
 807bcc6:      	jne	0x807bcb4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x144>
 807bcc8:      	add	esp, 0x127c
 807bcce:      	mov	eax, esi
 807bcd0:      	pop	ebx
 807bcd1:      	pop	esi
 807bcd2:      	pop	edi
 807bcd3:      	pop	ebp
 807bcd4:      	ret
 807bcd5:      	movzx	eax, bx
 807bcd8:      	cmp	eax, dword ptr [0x9100424]
 807bcde:      	jge	0x807bc7b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10b>
 807bce0:      	imul	eax, eax, 0x1da90
 807bce6:      	mov	ecx, dword ptr [ebp - 0x1180]
 807bcec:      	add	eax, dword ptr [0x91005dc]
 807bcf2:      	cmp	dword ptr [eax + 0x4], ecx
 807bcf5:      	jne	0x807bc7b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10b>
 807bcf7:      	cmp	byte ptr [eax + 0x8], dl
 807bcfa:      	jne	0x807bc7b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10b>
 807bd00:      	movzx	ecx, word ptr [ebp - 0x1182]
 807bd07:      	lea	eax, [ebp - 0xc4]
 807bd0d:      	mov	edx, dword ptr [ebp - 0x11c4]
 807bd13:      	mov	dword ptr [esp + 0x18], eax
 807bd17:      	mov	eax, dword ptr [ebp - 0x11bc]
 807bd1d:      	mov	dword ptr [ebp - 0x11b4], ecx
 807bd23:      	mov	dword ptr [esp + 0x10], ecx
 807bd27:      	mov	ecx, dword ptr [ebp - 0x11c0]
 807bd2d:      	mov	dword ptr [esp + 0x14], edx
 807bd31:      	mov	edx, dword ptr [ebp - 0x11b8]
 807bd37:      	mov	dword ptr [esp + 0x8], eax
 807bd3b:      	mov	dword ptr [esp + 0xc], ecx
 807bd3f:      	mov	ecx, dword ptr [ebp + 0x8]
 807bd42:      	mov	dword ptr [esp + 0x4], edx
 807bd46:      	mov	dword ptr [esp], ecx
 807bd49:      	call	0x807a460 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)>
 807bd4e:      	test	al, al
 807bd50:      	jne	0x807bd95 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x225>
 807bd52:      	call	0x804d108 <pthread_self@plt>
 807bd57:      	mov	ecx, dword ptr [ebp - 0x11b8]
 807bd5d:      	mov	dword ptr [esp + 0x8], 0x812b8a0
 807bd65:      	mov	dword ptr [esp], 0x825b000
 807bd6c:      	mov	dword ptr [esp + 0xc], ecx
 807bd70:      	mov	dword ptr [esp + 0x4], eax
 807bd74:      	call	0x8069c30 <CLogManager::addLogOnTime(int, char const*, ...)>
 807bd79:      	jmp	0x807bca2 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x132>
 807bd7e:      	cmp	bx, 0x3ff
 807bd83:      	ja	0x807bc7b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10b>
 807bd89:      	lea	esi, [esi + eiz]
 807bd90:      	jmp	0x807bd00 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x190>
 807bd95:      	movzx	eax, byte ptr [ebp - 0x11c4]
 807bd9c:      	movzx	edx, byte ptr [ebp - 0xa8]
 807bda3:      	cmp	al, 0x3c
 807bda5:      	ja	0x807beb0 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x340>
 807bdab:      	cmp	dl, 0xa
 807bdae:      	ja	0x807beb0 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x340>
 807bdb4:      	movzx	ecx, al
 807bdb7:      	movzx	edx, dl
 807bdba:      	lea	eax, [ecx + 4*ecx]
 807bdbd:      	lea	eax, [edx + 2*eax]
 807bdc0:      	shl	eax, 0x4
 807bdc3:      	movzx	edx, byte ptr [eax + 0x8258940]
 807bdca:      	mov	byte ptr [ebp - 0x3c], dl
 807bdcd:      	movzx	edx, byte ptr [eax + 0x8258941]
 807bdd4:      	cmp	byte ptr [ebp - 0x3c], 0x0
 807bdd8:      	mov	byte ptr [ebp - 0x3b], dl
 807bddb:      	movzx	edx, byte ptr [eax + 0x8258942]
 807bde2:      	mov	byte ptr [ebp - 0x3a], dl
 807bde5:      	movzx	edx, byte ptr [eax + 0x8258943]
 807bdec:      	mov	byte ptr [ebp - 0x39], dl
 807bdef:      	movzx	edx, byte ptr [eax + 0x8258944]
 807bdf6:      	mov	byte ptr [ebp - 0x38], dl
 807bdf9:      	movzx	edx, byte ptr [eax + 0x8258945]
 807be00:      	mov	byte ptr [ebp - 0x37], dl
 807be03:      	movzx	edx, word ptr [eax + 0x8258946]
 807be0a:      	mov	word ptr [ebp - 0x36], dx
 807be0e:      	mov	edx, dword ptr [eax + 0x8258948]
 807be14:      	mov	eax, dword ptr [eax + 0x825894c]
 807be1a:      	mov	dword ptr [ebp - 0x34], edx
 807be1d:      	mov	dword ptr [ebp - 0x30], eax
 807be20:      	je	0x807beb0 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x340>
 807be26:      	movzx	eax, word ptr [ebp - 0x11b4]
 807be2d:      	cmp	byte ptr [ebp - 0x1197], 0x3
 807be34:      	mov	word ptr [ebp - 0x1196], ax
 807be3b:      	movzx	ax, byte ptr [ebp - 0x39]
 807be40:      	je	0x807c1eb <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x67b>
 807be46:      	cmp	byte ptr [ebp - 0x1197], 0x4
 807be4d:      	je	0x807c18c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x61c>
 807be53:      	xor	esi, esi
 807be55:      	cmp	byte ptr [ebp - 0x1197], 0x2
 807be5c:      	ja	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807be62:      	movzx	eax, ax
 807be65:      	movzx	ebx, bx
 807be68:      	mov	dword ptr [esp + 0x8], eax
 807be6c:      	movzx	eax, byte ptr [ebp - 0x1197]
 807be73:      	imul	edx, ebx, 0x1da90
 807be79:      	add	edx, dword ptr [0x91005dc]
 807be7f:      	mov	dword ptr [esp + 0x4], ecx
 807be83:      	mov	dword ptr [ebp - 0x11cc], ebx
 807be89:      	imul	eax, eax, 0x554
 807be8f:      	lea	eax, [eax + edx + 0x280]
 807be96:      	mov	dword ptr [esp], eax
 807be99:      	call	0x80944d0 <XBATTLE_HENCH::chkPrecondToUseSkill(unsigned char, unsigned short)>
 807be9e:      	cmp	al, 0x1
 807bea0:      	je	0x807bee5 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x375>
 807bea2:      	movzx	esi, al
 807bea5:      	jmp	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807beaa:      	lea	esi, [esi]
 807beb0:      	mov	esi, 0x9
 807beb5:      	jmp	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807beba:      	mov	esi, eax
 807bebc:      	mov	eax, dword ptr [ebp - 0x24]
 807bebf:      	cmp	dword ptr [ebp - 0x11d0], eax
 807bec5:      	je	0x807c1d4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x664>
 807becb:      	mov	ebx, dword ptr [eax]
 807becd:      	mov	dword ptr [esp], eax
 807bed0:      	call	0x804c628 <_ZdlPv@plt>
 807bed5:      	cmp	ebx, dword ptr [ebp - 0x11d0]
 807bedb:      	je	0x807c1d4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x664>
 807bee1:      	mov	eax, ebx
 807bee3:      	jmp	0x807becb <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x35b>
 807bee5:      	movzx	edx, byte ptr [ebp - 0x116d]
 807beec:      	movzx	eax, byte ptr [ebp - 0x1175]
 807bef3:      	movzx	ecx, word ptr [ebp - 0x116c]
 807befa:      	mov	byte ptr [ebp - 0x1193], dl
 807bf00:      	cmp	byte ptr [ebp - 0x1193], 0x3
 807bf07:      	mov	dword ptr [ebp - 0x11ac], edx
 807bf0d:      	mov	edx, eax
 807bf0f:      	mov	dword ptr [ebp - 0x11b0], eax
 807bf15:      	mov	dword ptr [ebp - 0x11c8], ecx
 807bf1b:      	mov	word ptr [ebp - 0x1192], cx
 807bf22:      	je	0x807c019 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x4a9>
 807bf28:      	cmp	byte ptr [ebp - 0x1193], 0x4
 807bf2f:      	je	0x807bf90 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x420>
 807bf31:      	cmp	byte ptr [ebp - 0x1193], 0x2
 807bf38:      	ja	0x807bf64 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x3f4>
 807bf3a:      	movzx	eax, word ptr [ebp - 0x1192]
 807bf41:      	cmp	eax, dword ptr [0x9100424]
 807bf47:      	jge	0x807bf64 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x3f4>
 807bf49:      	imul	eax, eax, 0x1da90
 807bf4f:      	mov	ecx, dword ptr [ebp - 0x1174]
 807bf55:      	add	eax, dword ptr [0x91005dc]
 807bf5b:      	cmp	ecx, dword ptr [eax + 0x4]
 807bf5e:      	je	0x807c1dc <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x66c>
 807bf64:      	call	0x804d108 <pthread_self@plt>
 807bf69:      	mov	edx, dword ptr [ebp - 0x11c8]
 807bf6f:      	mov	dword ptr [esp + 0x8], 0x812b8ec
 807bf77:      	mov	dword ptr [esp], 0x825b000
 807bf7e:      	mov	dword ptr [esp + 0xc], edx
 807bf82:      	mov	dword ptr [esp + 0x4], eax
 807bf86:      	call	0x8069c30 <CLogManager::addLogOnTime(int, char const*, ...)>
 807bf8b:      	jmp	0x807bca2 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x132>
 807bf90:      	cmp	word ptr [ebp - 0x1192], 0x3ff
 807bf99:      	ja	0x807bf64 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x3f4>
 807bf9b:      	movzx	edx, word ptr [ebp - 0x1178]
 807bfa2:      	lea	ecx, [ebp - 0x14c]
 807bfa8:      	mov	eax, dword ptr [ebp - 0x11c4]
 807bfae:      	mov	dword ptr [esp + 0x18], ecx
 807bfb2:      	mov	ecx, dword ptr [ebp - 0x11ac]
 807bfb8:      	mov	dword ptr [ebp - 0x11a8], edx
 807bfbe:      	mov	dword ptr [esp + 0x10], edx
 807bfc2:      	mov	edx, dword ptr [ebp - 0x11b0]
 807bfc8:      	mov	dword ptr [esp + 0x14], eax
 807bfcc:      	mov	eax, dword ptr [ebp - 0x11c8]
 807bfd2:      	mov	dword ptr [esp + 0x8], ecx
 807bfd6:      	mov	dword ptr [esp + 0xc], edx
 807bfda:      	mov	edx, dword ptr [ebp + 0x8]
 807bfdd:      	mov	dword ptr [esp + 0x4], eax
 807bfe1:      	mov	dword ptr [esp], edx
 807bfe4:      	call	0x807a460 <CSkillDriver::GetCreatureInfo(unsigned short, unsigned char, unsigned char, unsigned short, unsigned char, st_SkillVariables*)>
 807bfe9:      	test	al, al
 807bfeb:      	jne	0x807c02d <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x4bd>
 807bfed:      	call	0x804d108 <pthread_self@plt>
 807bff2:      	mov	ecx, dword ptr [ebp - 0x11c8]
 807bff8:      	mov	dword ptr [esp + 0x8], 0x812b93c
 807c000:      	mov	dword ptr [esp], 0x825b000
 807c007:      	mov	dword ptr [esp + 0xc], ecx
 807c00b:      	mov	dword ptr [esp + 0x4], eax
 807c00f:      	call	0x8069c30 <CLogManager::addLogOnTime(int, char const*, ...)>
 807c014:      	jmp	0x807bca2 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x132>
 807c019:      	movzx	eax, cx
 807c01c:      	cmp	eax, dword ptr [0x9100424]
 807c022:      	jge	0x807bf64 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x3f4>
 807c028:      	jmp	0x807bf49 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x3d9>
 807c02d:      	movzx	eax, byte ptr [ebp - 0x1193]
 807c034:      	movzx	ecx, word ptr [ebp - 0x1196]
 807c03b:      	movzx	edx, byte ptr [ebp - 0x1197]
 807c042:      	mov	dword ptr [ebp - 0x1190], eax
 807c048:      	mov	dword ptr [esp + 0x18], eax
 807c04c:      	movzx	eax, byte ptr [ebp - 0x128]
 807c053:      	mov	dword ptr [ebp - 0x118c], edx
 807c059:      	mov	dword ptr [ebp - 0x1188], ecx
 807c05f:      	mov	dword ptr [esp + 0x14], edx
 807c063:      	mov	dword ptr [esp + 0x10], eax
 807c067:      	movzx	eax, byte ptr [ebp - 0x12c]
 807c06e:      	mov	dword ptr [esp + 0xc], eax
 807c072:      	movzx	eax, byte ptr [ebp - 0xa0]
 807c079:      	mov	dword ptr [esp + 0x8], eax
 807c07d:      	movzx	eax, byte ptr [ebp - 0xa4]
 807c084:      	mov	dword ptr [esp + 0x4], eax
 807c088:      	movzx	eax, byte ptr [ecx + 0x825c000]
 807c08f:      	imul	eax, eax, 0x2ba25c
 807c095:      	add	eax, dword ptr [0x91005e0]
 807c09b:      	mov	dword ptr [esp], eax
 807c09e:      	call	0x80d0830 <X_ZONE::CheckPKAble(unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char)>
 807c0a3:      	test	al, al
 807c0a5:      	je	0x807cff5 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1485>
 807c0ab:      	mov	eax, dword ptr [edi + 0x17]
 807c0ae:      	cmp	word ptr [ebp - 0x1182], 0x47
 807c0b6:      	mov	dword ptr [0x8247801], eax
 807c0bb:      	mov	eax, dword ptr [edi + 0x1b]
 807c0be:      	mov	dword ptr [0x8247805], eax
 807c0c3:      	je	0x807cfd1 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1461>
 807c0c9:      	mov	eax, dword ptr [ebp - 0x11c8]
 807c0cf:      	mov	edx, dword ptr [ebp - 0x11ac]
 807c0d5:      	mov	ecx, dword ptr [ebp - 0x11b8]
 807c0db:      	mov	dword ptr [esp + 0x10], eax
 807c0df:      	mov	eax, dword ptr [ebp - 0x11bc]
 807c0e5:      	mov	dword ptr [esp + 0xc], edx
 807c0e9:      	mov	edx, dword ptr [ebp + 0x8]
 807c0ec:      	mov	dword ptr [esp + 0x8], ecx
 807c0f0:      	mov	dword ptr [esp + 0x4], eax
 807c0f4:      	mov	dword ptr [esp], edx
 807c0f7:      	call	0x8079d90 <CSkillDriver::GetBattleRelation(unsigned char, unsigned short, unsigned char, unsigned short)>
 807c0fc:      	cmp	byte ptr [eax + 0x8247801], 0x0
 807c103:      	je	0x807cf0f <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x139f>
 807c109:      	test	eax, eax
 807c10b:      	je	0x807c2c0 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x750>
 807c111:      	cmp	byte ptr [ebp - 0x1193], 0x3
 807c118:      	je	0x807cfae <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x143e>
 807c11e:      	cmp	byte ptr [ebp - 0x1193], 0x4
 807c125:      	je	0x807cf74 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1404>
 807c12b:      	xor	esi, esi
 807c12d:      	cmp	byte ptr [ebp - 0x1193], 0x2
 807c134:      	ja	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807c13a:      	movzx	edx, word ptr [ebp - 0x1192]
 807c141:      	imul	eax, dword ptr [ebp - 0x1190], 0x554
 807c14b:      	imul	edx, edx, 0x1da90
 807c151:      	add	edx, dword ptr [0x91005dc]
 807c157:      	lea	eax, [eax + edx + 0x280]
 807c15e:      	mov	dword ptr [esp], eax
 807c161:      	call	0x8092040 <XBATTLE_HENCH::chkPrecondSkillToBeApplied()>
 807c166:      	cmp	al, 0x1
 807c168:      	jne	0x807bea2 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x332>
 807c16e:      	movzx	eax, word ptr [ebp - 0x124]
 807c175:      	cmp	word ptr [ebp - 0x9c], ax
 807c17c:      	je	0x807c21b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x6ab>
 807c182:      	mov	esi, 0x8
 807c187:      	jmp	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807c18c:      	movzx	eax, ax
 807c18f:      	movzx	ebx, bx
 807c192:      	mov	dword ptr [esp + 0x8], eax
 807c196:      	movzx	eax, word ptr [ebp - 0x1196]
 807c19d:      	mov	dword ptr [esp + 0x4], ecx
 807c1a1:      	mov	dword ptr [ebp - 0x11cc], ebx
 807c1a7:      	movzx	edx, byte ptr [eax + 0x825c000]
 807c1ae:      	imul	eax, ebx, 0x524
 807c1b4:      	imul	edx, edx, 0x2ba25c
 807c1ba:      	add	edx, dword ptr [0x91005e0]
 807c1c0:      	lea	eax, [eax + edx + 0x10e410]
 807c1c7:      	mov	dword ptr [esp], eax
 807c1ca:      	call	0x80c1070 <XMOB::chkPrecondToUseSkill(unsigned char, unsigned short)>
 807c1cf:      	jmp	0x807be9e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x32e>
 807c1d4:      	mov	dword ptr [esp], esi
 807c1d7:      	call	0x804d058 <_Unwind_Resume@plt>
 807c1dc:      	cmp	byte ptr [eax + 0x8], dl
 807c1df:      	nop
 807c1e0:      	jne	0x807bf64 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x3f4>
 807c1e6:      	jmp	0x807bf9b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x42b>
 807c1eb:      	movzx	eax, ax
 807c1ee:      	movzx	ebx, bx
 807c1f1:      	mov	dword ptr [esp + 0x8], eax
 807c1f5:      	imul	eax, ebx, 0x1da90
 807c1fb:      	add	eax, dword ptr [0x91005dc]
 807c201:      	mov	dword ptr [esp + 0x4], ecx
 807c205:      	mov	dword ptr [ebp - 0x11cc], ebx
 807c20b:      	add	eax, 0x6c
 807c20e:      	mov	dword ptr [esp], eax
 807c211:      	call	0x80a37a0 <XHERO::chkPrecondToUseSkill(unsigned char, unsigned short)>
 807c216:      	jmp	0x807be9e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x32e>
 807c21b:      	mov	eax, dword ptr [ebp - 0x12c]
 807c221:      	mov	edx, dword ptr [ebp - 0x128]
 807c227:      	mov	ecx, dword ptr [ebp - 0x11b4]
 807c22d:      	mov	dword ptr [esp + 0x1c], eax
 807c231:      	mov	eax, dword ptr [ebp - 0xa4]
 807c237:      	mov	dword ptr [esp + 0x20], edx
 807c23b:      	mov	edx, dword ptr [ebp - 0xa0]
 807c241:      	mov	dword ptr [esp + 0x10], ecx
 807c245:      	mov	ecx, dword ptr [ebp - 0x11b8]
 807c24b:      	mov	dword ptr [esp + 0x14], eax
 807c24f:      	mov	eax, dword ptr [ebp - 0x11c0]
 807c255:      	mov	dword ptr [esp + 0x18], edx
 807c259:      	mov	edx, dword ptr [ebp - 0x11bc]
 807c25f:      	mov	dword ptr [esp + 0x4], ecx
 807c263:      	mov	dword ptr [esp + 0xc], eax
 807c267:      	mov	eax, dword ptr [ebp + 0x8]
 807c26a:      	mov	dword ptr [esp + 0x8], edx
 807c26e:      	mov	dword ptr [esp], eax
 807c271:      	call	0x807a7c0 <CSkillDriver::CheckSkillEnabledMap(unsigned short, unsigned char, unsigned char, unsigned short, _POINT, _POINT)>
 807c276:      	test	al, al
 807c278:      	je	0x807c182 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x612>
 807c27e:      	mov	eax, dword ptr [ebp - 0x128]
 807c284:      	movzx	ebx, byte ptr [ebp - 0x38]
 807c288:      	mov	dword ptr [esp + 0xc], eax
 807c28c:      	mov	eax, dword ptr [ebp - 0x12c]
 807c292:      	mov	dword ptr [esp + 0x8], eax
 807c296:      	mov	eax, dword ptr [ebp - 0xa0]
 807c29c:      	mov	dword ptr [esp + 0x4], eax
 807c2a0:      	mov	eax, dword ptr [ebp - 0xa4]
 807c2a6:      	mov	dword ptr [esp], eax
 807c2a9:      	call	0x8090ee0 <xGetTileDistance(int, int, int, int)>
 807c2ae:      	movzx	dx, bl
 807c2b2:      	mov	esi, 0x3
 807c2b7:      	cmp	ax, dx
 807c2ba:      	ja	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807c2c0:      	cmp	byte ptr [ebp - 0x1197], 0x3
 807c2c7:      	mov	byte ptr [ebp - 0xd], 0x1
 807c2cb:      	mov	esi, dword ptr [ebp - 0x30]
 807c2ce:      	je	0x807cee7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1377>
 807c2d4:      	cmp	byte ptr [ebp - 0x1197], 0x4
 807c2db:      	je	0x807c397 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x827>
 807c2e1:      	cmp	byte ptr [ebp - 0x1197], 0x2
 807c2e8:      	ja	0x807c317 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x7a7>
 807c2ea:      	imul	eax, dword ptr [ebp - 0x11cc], 0x1da90
 807c2f4:      	imul	edx, dword ptr [ebp - 0x118c], 0x554
 807c2fe:      	add	edx, eax
 807c300:      	mov	eax, dword ptr [0x91005f4]
 807c305:      	add	edx, dword ptr [0x91005dc]
 807c30b:      	mov	dword ptr [edx + 0x778], eax
 807c311:      	mov	dword ptr [edx + 0x77c], esi
 807c317:      	lea	ecx, [ebp - 0x14c]
 807c31d:      	mov	edx, dword ptr [ebp - 0x11c4]
 807c323:      	lea	eax, [ebp - 0xd]
 807c326:      	mov	dword ptr [esp + 0xc], ecx
 807c32a:      	mov	ecx, dword ptr [ebp + 0x8]
 807c32d:      	mov	dword ptr [esp + 0x18], eax
 807c331:      	lea	eax, [ebp - 0x12]
 807c334:      	mov	dword ptr [esp + 0x14], eax
 807c338:      	lea	eax, [ebp - 0x10]
 807c33b:      	mov	dword ptr [esp + 0x10], eax
 807c33f:      	lea	eax, [ebp - 0xc4]
 807c345:      	mov	dword ptr [esp + 0x1c], 0x0
 807c34d:      	mov	dword ptr [esp + 0x8], eax
 807c351:      	mov	dword ptr [esp + 0x4], edx
 807c355:      	mov	eax, dword ptr [ecx]
 807c357:      	mov	dword ptr [esp], eax
 807c35a:      	call	0x804e650 <CActiveSkillFormula::CallSkill(unsigned char, st_SkillVariables*, st_SkillVariables*, unsigned short*, unsigned short*, bool*, bool)>
 807c35f:      	cmp	byte ptr [ebp - 0xc8], 0x2
 807c366:      	mov	byte ptr [ebp - 0x119b], al
 807c36c:      	ja	0x807c382 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x812>
 807c36e:      	movzx	eax, byte ptr [edi + 0x29]
 807c372:      	cmp	al, 0xe
 807c374:      	je	0x807cf0f <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x139f>
 807c37a:      	cmp	al, 0xb
 807c37c:      	je	0x807cf0f <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x139f>
 807c382:      	cmp	byte ptr [ebp - 0x119b], 0x1
 807c389:      	je	0x807c3eb <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x87b>
 807c38b:      	movzx	esi, byte ptr [ebp - 0x119b]
 807c392:      	jmp	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807c397:      	mov	edx, dword ptr [ebp - 0x1188]
 807c39d:      	imul	ecx, dword ptr [ebp - 0x11cc], 0x524
 807c3a7:      	mov	ebx, dword ptr [0x91005e0]
 807c3ad:      	movzx	eax, byte ptr [edx + 0x825c000]
 807c3b4:      	mov	edx, dword ptr [0x91005f4]
 807c3ba:      	imul	eax, eax, 0x2ba25c
 807c3c0:      	lea	eax, [ecx + eax]
 807c3c3:      	mov	dword ptr [eax + ebx + 0x10e918], edx
 807c3ca:      	mov	edx, dword ptr [ebp - 0x1188]
 807c3d0:      	movzx	eax, byte ptr [edx + 0x825c000]
 807c3d7:      	imul	eax, eax, 0x2ba25c
 807c3dd:      	add	ecx, eax
 807c3df:      	mov	dword ptr [ecx + ebx + 0x10e91c], esi
 807c3e6:      	jmp	0x807c317 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x7a7>
 807c3eb:      	mov	eax, dword ptr [ebp - 0x34]
 807c3ee:      	lea	ecx, [ebp - 0x2c]
 807c3f1:      	movzx	edx, word ptr [ebp - 0x10]
 807c3f5:      	cmp	byte ptr [ebp - 0x11a3], 0x0
 807c3fc:      	mov	dword ptr [ebp - 0x11d8], ecx
 807c402:      	mov	dword ptr [ebp - 0x11a0], eax
 807c408:      	mov	word ptr [ebp - 0x119a], dx
 807c40f:      	mov	dword ptr [ebp - 0x2c], ecx
 807c412:      	mov	dword ptr [ebp - 0x28], ecx
 807c415:      	je	0x807ca81 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf11>
 807c41b:      	cmp	word ptr [ebp - 0x1178], 0x47
 807c423:      	je	0x807ca6d <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xefd>
 807c429:      	lea	eax, [edi + 0x1f]
 807c42c:      	mov	dword ptr [esp + 0x20], eax
 807c430:      	lea	eax, [edi + 0x17]
 807c433:      	mov	dword ptr [esp + 0x1c], eax
 807c437:      	movzx	eax, byte ptr [ebp - 0x37]
 807c43b:      	lea	ecx, [ebp - 0xc4]
 807c441:      	mov	edx, dword ptr [ebp - 0x11c8]
 807c447:      	mov	dword ptr [esp + 0x18], ecx
 807c44b:      	lea	ecx, [ebp - 0x24]
 807c44e:      	mov	dword ptr [esp + 0x8], ecx
 807c452:      	mov	dword ptr [esp + 0x14], eax
 807c456:      	lea	eax, [ebp - 0x14c]
 807c45c:      	mov	dword ptr [esp + 0x10], eax
 807c460:      	mov	eax, dword ptr [ebp - 0x11a8]
 807c466:      	mov	dword ptr [esp + 0xc], edx
 807c46a:      	mov	edx, dword ptr [ebp + 0x8]
 807c46d:      	mov	dword ptr [esp + 0x4], eax
 807c471:      	mov	dword ptr [esp], edx
 807c474:      	call	0x807afa0 <CSkillDriver::GetTargetCreatureList(unsigned short, std::list<st_SkillVariables, std::allocator<st_SkillVariables>>*, unsigned short, st_SkillVariables*, unsigned char, st_SkillVariables*, unsigned char*, unsigned char*)>
 807c479:      	movzx	eax, word ptr [ebp - 0x12]
 807c47d:      	movzx	ecx, byte ptr [ebp - 0xd]
 807c481:      	movzx	edx, word ptr [ebp - 0x10]
 807c485:      	mov	word ptr [ebp - 0x1168], ax
 807c48c:      	mov	eax, dword ptr [ebp - 0x24]
 807c48f:      	cmp	eax, dword ptr [ebp - 0x11d0]
 807c495:      	mov	byte ptr [ebp - 0x1165], cl
 807c49b:      	lea	ecx, [ebp - 0x1c]
 807c49e:      	mov	word ptr [ebp - 0x116a], dx
 807c4a5:      	mov	dword ptr [ebp - 0x11d4], ecx
 807c4ab:      	mov	dword ptr [ebp - 0x1c], ecx
 807c4ae:      	mov	dword ptr [ebp - 0x18], ecx
 807c4b1:      	je	0x807c52b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x9bb>
 807c4b3:      	mov	ebx, eax
 807c4b5:      	mov	edi, eax
 807c4b7:      	mov	dword ptr [esp], 0x90
 807c4be:      	call	0x804cc28 <_Znwj@plt>
 807c4c3:      	mov	edx, eax
 807c4c5:      	mov	esi, eax
 807c4c7:      	add	edx, 0x8
 807c4ca:      	je	0x807c4e3 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x973>
 807c4cc:      	lea	eax, [ebx + 0x8]
 807c4cf:      	mov	dword ptr [esp + 0x8], 0x88
 807c4d7:      	mov	dword ptr [esp + 0x4], eax
 807c4db:      	mov	dword ptr [esp], edx
 807c4de:      	call	0x804cac8 <memcpy@plt>
 807c4e3:      	lea	ecx, [ebp - 0x1c]
 807c4e6:      	mov	dword ptr [esp + 0x4], ecx
 807c4ea:      	mov	dword ptr [esp], esi
 807c4ed:      	call	0x804cfa8 <_ZNSt15_List_node_base4hookEPS_@plt>
 807c4f2:      	mov	edi, dword ptr [edi]
 807c4f4:      	cmp	edi, dword ptr [ebp - 0x11d0]
 807c4fa:      	je	0x807c52b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x9bb>
 807c4fc:      	mov	ebx, edi
 807c4fe:      	jmp	0x807c4b7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x947>
 807c500:      	mov	esi, eax
 807c502:      	mov	eax, dword ptr [ebp - 0x1c]
 807c505:      	cmp	dword ptr [ebp - 0x11d4], eax
 807c50b:      	je	0x807c5de <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa6e>
 807c511:      	mov	ebx, dword ptr [eax]
 807c513:      	mov	dword ptr [esp], eax
 807c516:      	call	0x804c628 <_ZdlPv@plt>
 807c51b:      	cmp	dword ptr [ebp - 0x11d4], ebx
 807c521:      	je	0x807c5de <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa6e>
 807c527:      	mov	eax, ebx
 807c529:      	jmp	0x807c511 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x9a1>
 807c52b:      	lea	eax, [ebp - 0x2c]
 807c52e:      	mov	edx, dword ptr [ebp - 0x11c4]
 807c534:      	mov	dword ptr [esp + 0xac], eax
 807c53b:      	movzx	eax, byte ptr [ebp - 0x1165]
 807c542:      	mov	ecx, dword ptr [ebp - 0x11a0]
 807c548:      	mov	dword ptr [esp + 0x9c], edx
 807c54f:      	mov	edx, dword ptr [ebp - 0x1180]
 807c555:      	mov	dword ptr [esp + 0xa8], eax
 807c55c:      	movzx	eax, word ptr [ebp - 0x1168]
 807c563:      	mov	dword ptr [esp + 0x98], ecx
 807c56a:      	lea	ecx, [esp + 0x4]
 807c56e:      	mov	dword ptr [esp + 0x8c], edx
 807c575:      	xor	edx, edx
 807c577:      	mov	dword ptr [esp + 0xa4], eax
 807c57e:      	movzx	eax, byte ptr [ebp - 0x11a1]
 807c585:      	mov	dword ptr [esp + 0xa0], eax
 807c58c:      	movzx	eax, word ptr [ebp - 0x116a]
 807c593:      	mov	dword ptr [esp + 0x94], eax
 807c59a:      	lea	eax, [ebp - 0x1c]
 807c59d:      	mov	dword ptr [esp + 0x90], eax
 807c5a4:      	cmp	edx, 0x88
 807c5aa:      	jb	0x807c64b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xadb>
 807c5b0:      	mov	ecx, dword ptr [ebp + 0x8]
 807c5b3:      	mov	dword ptr [esp], ecx
 807c5b6:      	call	0x807b350 <CSkillDriver::ApplyDamageToMutipleCreatures(st_SkillVariables, unsigned int, std::list<st_SkillVariables, std::allocator<st_SkillVariables>>, unsigned short, unsigned int, unsigned char, unsigned char, unsigned short, bool, std::list<PACKET_CREATURE_EFFECT, std::allocator<PACKET_CREATURE_EFFECT>>*)>
 807c5bb:      	mov	eax, dword ptr [ebp - 0x1c]
 807c5be:      	cmp	dword ptr [ebp - 0x11d4], eax
 807c5c4:      	je	0x807c607 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa97>
 807c5c6:      	mov	ebx, dword ptr [eax]
 807c5c8:      	mov	dword ptr [esp], eax
 807c5cb:      	call	0x804c628 <_ZdlPv@plt>
 807c5d0:      	cmp	dword ptr [ebp - 0x11d4], ebx
 807c5d6:      	je	0x807c607 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa97>
 807c5d8:      	mov	eax, ebx
 807c5da:      	jmp	0x807c5c6 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa56>
 807c5dc:      	mov	esi, eax
 807c5de:      	mov	eax, dword ptr [ebp - 0x2c]
 807c5e1:      	cmp	dword ptr [ebp - 0x11d8], eax
 807c5e7:      	je	0x807bebc <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x34c>
 807c5ed:      	mov	ebx, dword ptr [eax]
 807c5ef:      	mov	dword ptr [esp], eax
 807c5f2:      	call	0x804c628 <_ZdlPv@plt>
 807c5f7:      	cmp	ebx, dword ptr [ebp - 0x11d8]
 807c5fd:      	je	0x807bebc <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x34c>
 807c603:      	mov	eax, ebx
 807c605:      	jmp	0x807c5ed <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa7d>
 807c607:      	mov	eax, dword ptr [ebp - 0x24]
 807c60a:      	cmp	dword ptr [ebp - 0x11d0], eax
 807c610:      	je	0x807c65e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xaee>
 807c612:      	mov	ebx, dword ptr [eax]
 807c614:      	mov	dword ptr [esp], eax
 807c617:      	call	0x804c628 <_ZdlPv@plt>
 807c61c:      	cmp	dword ptr [ebp - 0x11d0], ebx
 807c622:      	je	0x807c65e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xaee>
 807c624:      	mov	eax, ebx
 807c626:      	jmp	0x807c612 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xaa2>
 807c628:      	mov	esi, eax
 807c62a:      	mov	eax, dword ptr [ebp - 0x1c]
 807c62d:      	cmp	dword ptr [ebp - 0x11d4], eax
 807c633:      	je	0x807c5de <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa6e>
 807c635:      	mov	ebx, dword ptr [eax]
 807c637:      	mov	dword ptr [esp], eax
 807c63a:      	call	0x804c628 <_ZdlPv@plt>
 807c63f:      	cmp	dword ptr [ebp - 0x11d4], ebx
 807c645:      	je	0x807c5de <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa6e>
 807c647:      	mov	eax, ebx
 807c649:      	jmp	0x807c635 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xac5>
 807c64b:      	movzx	eax, byte ptr [ebp + edx - 0xc4]
 807c653:      	mov	byte ptr [ecx + edx], al
 807c656:      	add	edx, 0x1
 807c659:      	jmp	0x807c5a4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa34>
 807c65e:      	lea	eax, [ebp - 0x24]
 807c661:      	mov	dword ptr [ebp - 0x24], eax
 807c664:      	mov	dword ptr [ebp - 0x20], eax
 807c667:      	mov	byte ptr [ebp - 0x1198], 0x0
 807c66e:      	cmp	byte ptr [ebp - 0x1179], 0x4
 807c675:      	je	0x807c6b4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb44>
 807c677:      	movzx	edx, word ptr [ebp - 0xae]
 807c67e:      	movzx	ax, byte ptr [ebp - 0x39]
 807c683:      	mov	ecx, edx
 807c685:      	sub	cx, ax
 807c688:      	cmp	dx, ax
 807c68b:      	sbb	eax, eax
 807c68d:      	not	eax
 807c68f:      	and	ecx, eax
 807c691:      	cmp	byte ptr [ebp - 0x1197], 0x3
 807c698:      	je	0x807ca02 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xe92>
 807c69e:      	cmp	byte ptr [ebp - 0x1197], 0x4
 807c6a5:      	je	0x807c9bc <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xe4c>
 807c6ab:      	cmp	byte ptr [ebp - 0x1197], 0x2
 807c6b2:      	jbe	0x807c6f4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb84>
 807c6b4:      	mov	eax, dword ptr [ebp + 0x10]
 807c6b7:      	movzx	edx, word ptr [ebp - 0x119a]
 807c6be:      	cmp	byte ptr [ebp - 0x119b], 0x1
 807c6c5:      	mov	word ptr [eax], dx
 807c6c8:      	je	0x807c741 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xbd1>
 807c6ca:      	cmp	byte ptr [ebp - 0x119b], 0xe
 807c6d1:      	je	0x807c741 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xbd1>
 807c6d3:      	mov	eax, dword ptr [ebp - 0x2c]
 807c6d6:      	cmp	dword ptr [ebp - 0x11d8], eax
 807c6dc:      	je	0x807c72e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xbbe>
 807c6de:      	mov	ebx, dword ptr [eax]
 807c6e0:      	mov	dword ptr [esp], eax
 807c6e3:      	call	0x804c628 <_ZdlPv@plt>
 807c6e8:      	cmp	dword ptr [ebp - 0x11d8], ebx
 807c6ee:      	je	0x807c72e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xbbe>
 807c6f0:      	mov	eax, ebx
 807c6f2:      	jmp	0x807c6de <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb6e>
 807c6f4:      	movzx	eax, cx
 807c6f7:      	mov	dword ptr [esp + 0x8], eax
 807c6fb:      	imul	edx, dword ptr [ebp - 0x11cc], 0x1da90
 807c705:      	imul	eax, dword ptr [ebp - 0x118c], 0x554
 807c70f:      	add	edx, dword ptr [0x91005dc]
 807c715:      	mov	dword ptr [esp + 0x4], 0xb
 807c71d:      	lea	eax, [eax + edx + 0x280]
 807c724:      	mov	dword ptr [esp], eax
 807c727:      	call	0x80931c0 <XBATTLE_HENCH::SetAsyncSTS(unsigned char, unsigned short)>
 807c72c:      	jmp	0x807c6b4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb44>
 807c72e:      	lea	eax, [ebp - 0x2c]
 807c731:      	mov	esi, 0x1
 807c736:      	mov	dword ptr [ebp - 0x2c], eax
 807c739:      	mov	dword ptr [ebp - 0x28], eax
 807c73c:      	jmp	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807c741:      	mov	eax, dword ptr [ebp - 0x12c]
 807c747:      	lea	edi, [ebp - 0x115a]
 807c74d:      	mov	dword ptr [esp], edi
 807c750:      	mov	esi, eax
 807c752:      	mov	eax, dword ptr [ebp - 0x128]
 807c758:      	shr	esi, 0x3
 807c75b:      	mov	ebx, eax
 807c75d:      	shr	ebx, 0x3
 807c760:      	call	0x80cd6e0 <XPACKET::XPACKET()>
 807c765:      	cmp	byte ptr [ebp - 0x11a3], 0x0
 807c76c:      	jne	0x807c8d5 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd65>
 807c772:      	cmp	byte ptr [ebp - 0x1179], 0x4
 807c779:      	je	0x807c7d8 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xc68>
 807c77b:      	call	0x807fb50 <noop()>
 807c780:      	movzx	eax, word ptr [ebp - 0x119a]
 807c787:      	mov	ecx, dword ptr [ebp - 0x11c4]
 807c78d:      	mov	edx, dword ptr [ebp - 0x11ac]
 807c793:      	mov	dword ptr [esp], edi
 807c796:      	mov	dword ptr [esp + 0x18], eax
 807c79a:      	movzx	eax, byte ptr [ebp - 0x119b]
 807c7a1:      	mov	dword ptr [esp + 0x14], ecx
 807c7a5:      	mov	ecx, dword ptr [ebp - 0x11bc]
 807c7ab:      	mov	dword ptr [esp + 0x8], edx
 807c7af:      	mov	dword ptr [esp + 0x10], eax
 807c7b3:      	mov	eax, dword ptr [ebp - 0x11c8]
 807c7b9:      	mov	dword ptr [esp + 0x4], ecx
 807c7bd:      	mov	dword ptr [esp + 0xc], eax
 807c7c1:      	call	0x80ce400 <MakeAlarmUseSkillPacket(XPACKET*, unsigned char, unsigned char, unsigned short, unsigned char, unsigned short, unsigned short)>
 807c7c6:      	mov	eax, dword ptr [ebp - 0x11b8]
 807c7cc:      	mov	dword ptr [esp + 0x4], edi
 807c7d0:      	mov	dword ptr [esp], eax
 807c7d3:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 807c7d8:      	mov	dword ptr [esp], edi
 807c7db:      	call	0x80cc790 <XPACKET::Clean()>
 807c7e0:      	movzx	eax, byte ptr [ebp - 0xa8]
 807c7e7:      	mov	edx, dword ptr [ebp - 0x11c4]
 807c7ed:      	mov	ecx, dword ptr [ebp - 0x11c8]
 807c7f3:      	mov	dword ptr [esp], edi
 807c7f6:      	mov	dword ptr [esp + 0x20], eax
 807c7fa:      	movzx	eax, word ptr [ebp - 0x119a]
 807c801:      	mov	dword ptr [esp + 0x18], edx
 807c805:      	mov	edx, dword ptr [ebp - 0x11b8]
 807c80b:      	mov	dword ptr [esp + 0x10], ecx
 807c80f:      	mov	ecx, dword ptr [ebp - 0x11bc]
 807c815:      	mov	dword ptr [esp + 0x1c], eax
 807c819:      	movzx	eax, byte ptr [ebp - 0x119b]
 807c820:      	mov	dword ptr [esp + 0x8], edx
 807c824:      	mov	dword ptr [esp + 0x4], ecx
 807c828:      	mov	dword ptr [esp + 0x14], eax
 807c82c:      	mov	eax, dword ptr [ebp - 0x11ac]
 807c832:      	mov	dword ptr [esp + 0xc], eax
 807c836:      	call	0x80ce380 <MakeCreatureUseSkillPacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned short, unsigned char, unsigned short, unsigned short, unsigned char)>
 807c83b:      	mov	eax, dword ptr [ebp - 0x11b8]
 807c841:      	mov	edx, esi
 807c843:      	mov	ecx, dword ptr [ebp - 0x11b4]
 807c849:      	mov	dword ptr [esp + 0x18], 0x2
 807c851:      	mov	dword ptr [esp + 0x14], 0x2
 807c859:      	mov	dword ptr [esp + 0x10], eax
 807c85d:      	movzx	eax, bl
 807c860:      	mov	dword ptr [esp + 0xc], eax
 807c864:      	movzx	eax, dl
 807c867:      	mov	dword ptr [esp + 0x8], eax
 807c86b:      	movzx	eax, byte ptr [ecx + 0x825c000]
 807c872:      	mov	dword ptr [esp + 0x4], edi
 807c876:      	imul	eax, eax, 0x2ba25c
 807c87c:      	add	eax, dword ptr [0x91005e0]
 807c882:      	mov	dword ptr [esp], eax
 807c885:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 807c88a:      	cmp	byte ptr [ebp - 0x1198], 0x0
 807c891:      	je	0x807c89c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd2c>
 807c893:      	cmp	byte ptr [ebp - 0x116d], 0x3
 807c89a:      	je	0x807c8a9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd39>
 807c89c:      	mov	dword ptr [esp], edi
 807c89f:      	call	0x80cd660 <XPACKET::~XPACKET()>
 807c8a4:      	jmp	0x807c6d3 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb63>
 807c8a9:      	movzx	eax, byte ptr [ebp - 0x11a2]
 807c8b0:      	mov	edx, dword ptr [ebp - 0x11c8]
 807c8b6:      	mov	ecx, dword ptr [ebp + 0x8]
 807c8b9:      	mov	dword ptr [esp + 0xc], eax
 807c8bd:      	mov	eax, dword ptr [ebp - 0x11c4]
 807c8c3:      	mov	dword ptr [esp + 0x4], edx
 807c8c7:      	mov	dword ptr [esp], ecx
 807c8ca:      	mov	dword ptr [esp + 0x8], eax
 807c8ce:      	call	0x8079c40 <CSkillDriver::SendStartEffectSkillPacket(unsigned short, unsigned char, unsigned char)>
 807c8d3:      	jmp	0x807c89c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd2c>
 807c8d5:      	mov	dword ptr [esp], edi
 807c8d8:      	call	0x80cc790 <XPACKET::Clean()>
 807c8dd:      	lea	eax, [ebp - 0x2c]
 807c8e0:      	mov	edx, dword ptr [ebp - 0x11c4]
 807c8e6:      	mov	dword ptr [esp + 0x20], eax
 807c8ea:      	movzx	eax, byte ptr [ebp - 0xa8]
 807c8f1:      	mov	ecx, dword ptr [ebp - 0x11c8]
 807c8f7:      	mov	dword ptr [esp], edi
 807c8fa:      	mov	dword ptr [esp + 0x18], edx
 807c8fe:      	mov	edx, dword ptr [ebp - 0x11b8]
 807c904:      	mov	dword ptr [esp + 0x1c], eax
 807c908:      	movzx	eax, byte ptr [ebp - 0x119b]
 807c90f:      	mov	dword ptr [esp + 0x10], ecx
 807c913:      	mov	ecx, dword ptr [ebp - 0x11bc]
 807c919:      	mov	dword ptr [esp + 0x8], edx
 807c91d:      	mov	dword ptr [esp + 0x14], eax
 807c921:      	mov	eax, dword ptr [ebp - 0x11ac]
 807c927:      	mov	dword ptr [esp + 0x4], ecx
 807c92b:      	mov	dword ptr [esp + 0xc], eax
 807c92f:      	call	0x80cfe80 <MakeCreatureUseAreaSkillPacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned short, unsigned char, unsigned short, unsigned char, std::list<PACKET_CREATURE_EFFECT, std::allocator<PACKET_CREATURE_EFFECT>>&)>
 807c934:      	mov	ecx, dword ptr [ebp - 0x11b4]
 807c93a:      	movzx	eax, bl
 807c93d:      	mov	edx, esi
 807c93f:      	mov	dword ptr [esp + 0xc], eax
 807c943:      	movzx	eax, dl
 807c946:      	mov	dword ptr [esp + 0x8], eax
 807c94a:      	mov	dword ptr [esp + 0x18], 0x2
 807c952:      	movzx	eax, byte ptr [ecx + 0x825c000]
 807c959:      	mov	dword ptr [esp + 0x14], 0x2
 807c961:      	mov	dword ptr [esp + 0x10], 0xffffffff
 807c969:      	mov	dword ptr [esp + 0x4], edi
 807c96d:      	imul	eax, eax, 0x2ba25c
 807c973:      	add	eax, dword ptr [0x91005e0]
 807c979:      	mov	dword ptr [esp], eax
 807c97c:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 807c981:      	cmp	byte ptr [ebp - 0x11a2], 0x0
 807c988:      	je	0x807c89c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd2c>
 807c98e:      	mov	ebx, dword ptr [ebp - 0x2c]
 807c991:      	cmp	ebx, dword ptr [ebp - 0x11d8]
 807c997:      	je	0x807c89c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd2c>
 807c99d:      	cmp	byte ptr [ebx + 0xd], 0x0
 807c9a1:      	je	0x807c9ad <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xe3d>
 807c9a3:      	cmp	byte ptr [ebx + 0x8], 0x3
 807c9a7:      	je	0x807ca40 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xed0>
 807c9ad:      	mov	ebx, dword ptr [ebx]
 807c9af:      	cmp	ebx, dword ptr [ebp - 0x11d8]
 807c9b5:      	jne	0x807c99d <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xe2d>
 807c9b7:      	jmp	0x807c89c <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xd2c>
 807c9bc:      	movzx	eax, cx
 807c9bf:      	mov	ecx, dword ptr [ebp - 0x1188]
 807c9c5:      	mov	dword ptr [esp + 0x8], eax
 807c9c9:      	imul	eax, dword ptr [ebp - 0x11cc], 0x524
 807c9d3:      	mov	dword ptr [esp + 0x4], 0xb
 807c9db:      	movzx	edx, byte ptr [ecx + 0x825c000]
 807c9e2:      	imul	edx, edx, 0x2ba25c
 807c9e8:      	add	edx, dword ptr [0x91005e0]
 807c9ee:      	lea	eax, [eax + edx + 0x10e410]
 807c9f5:      	mov	dword ptr [esp], eax
 807c9f8:      	call	0x80c1280 <XMOB::SetAsyncSTS(unsigned char, unsigned short)>
 807c9fd:      	jmp	0x807c6b4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb44>
 807ca02:      	movzx	eax, cx
 807ca05:      	mov	dword ptr [esp + 0x8], eax
 807ca09:      	imul	eax, dword ptr [ebp - 0x11cc], 0x1da90
 807ca13:      	add	eax, dword ptr [0x91005dc]
 807ca19:      	mov	dword ptr [esp + 0x4], 0xb
 807ca21:      	add	eax, 0x6c
 807ca24:      	mov	dword ptr [esp], eax
 807ca27:      	call	0x809c720 <XHERO::SetAsyncSTS(unsigned char, unsigned short)>
 807ca2c:      	jmp	0x807c6b4 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xb44>
 807ca31:      	mov	esi, eax
 807ca33:      	mov	dword ptr [esp], edi
 807ca36:      	call	0x80cd660 <XPACKET::~XPACKET()>
 807ca3b:      	jmp	0x807c5de <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xa6e>
 807ca40:      	movzx	eax, byte ptr [ebp - 0x11a2]
 807ca47:      	mov	edx, dword ptr [ebp - 0x11c4]
 807ca4d:      	mov	ecx, dword ptr [ebp + 0x8]
 807ca50:      	mov	dword ptr [esp + 0xc], eax
 807ca54:      	mov	dword ptr [esp + 0x8], edx
 807ca58:      	movzx	eax, word ptr [ebx + 0x9]
 807ca5c:      	mov	dword ptr [esp], ecx
 807ca5f:      	mov	dword ptr [esp + 0x4], eax
 807ca63:      	call	0x8079c40 <CSkillDriver::SendStartEffectSkillPacket(unsigned short, unsigned char, unsigned char)>
 807ca68:      	jmp	0x807c9ad <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xe3d>
 807ca6d:      	lea	eax, [edi + 0x1f]
 807ca70:      	mov	dword ptr [esp + 0x20], eax
 807ca74:      	mov	dword ptr [esp + 0x1c], 0x8247801
 807ca7c:      	jmp	0x807c437 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x8c7>
 807ca81:      	cmp	byte ptr [edi + 0x28], 0x0
 807ca85:      	jne	0x807cec9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1359>
 807ca8b:      	movzx	ebx, byte ptr [ebp - 0xc8]
 807ca92:      	cmp	bl, 0x2
 807ca95:      	ja	0x807cec9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1359>
 807ca9b:      	movzx	eax, word ptr [ebp - 0xd0]
 807caa2:      	cmp	ax, 0x64
 807caa6:      	jg	0x807ceba <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x134a>
 807caac:      	test	ax, ax
 807caaf:      	je	0x807cb01 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf91>
 807cab1:      	movsx	edx, ax
 807cab4:      	mov	eax, 0x64
 807cab9:      	sub	eax, edx
 807cabb:      	xor	edx, edx
 807cabd:      	push	eax
 807cabe:      	mov	eax, dword ptr [ebp - 0x11a0]
 807cac4:      	fild	dword ptr [esp]
 807cac7:      	fdiv	dword ptr [0x8127bc0]
 807cacd:      	fnstcw	word ptr [ebp - 0x115e]
 807cad3:      	mov	dword ptr [esp], edx
 807cad6:      	push	eax
 807cad7:      	movzx	eax, word ptr [ebp - 0x115e]
 807cade:      	mov	ah, 0xc
 807cae0:      	mov	word ptr [ebp - 0x1160], ax
 807cae7:      	fild	qword ptr [esp]
 807caea:      	add	esp, 0x8
 807caed:      	fmulp	st(1), st
 807caef:      	fldcw	word ptr [ebp - 0x1160]
 807caf5:      	fistp	dword ptr [ebp - 0x11a0]
 807cafb:      	fldcw	word ptr [ebp - 0x115e]
 807cb01:      	cmp	byte ptr [edi + 0x29], 0xa
 807cb05:      	je	0x807cde9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1279>
 807cb0b:      	mov	eax, dword ptr [ebp - 0x11b8]
 807cb11:      	lea	edx, [ebp - 0x14c]
 807cb17:      	mov	ecx, dword ptr [ebp - 0x11bc]
 807cb1d:      	mov	dword ptr [esp + 0x14], edx
 807cb21:      	mov	edx, dword ptr [ebp + 0x8]
 807cb24:      	mov	dword ptr [esp + 0x18], eax
 807cb28:      	movzx	eax, byte ptr [ebp - 0xa8]
 807cb2f:      	mov	dword ptr [esp + 0x1c], ecx
 807cb33:      	lea	ecx, [ebp - 0xc4]
 807cb39:      	mov	dword ptr [esp + 0x8], ecx
 807cb3d:      	mov	dword ptr [esp + 0x10], eax
 807cb41:      	movzx	eax, word ptr [ebp - 0x94]
 807cb48:      	mov	dword ptr [esp + 0xc], eax
 807cb4c:      	mov	eax, dword ptr [ebp - 0x11c4]
 807cb52:      	mov	dword ptr [esp + 0x4], eax
 807cb56:      	mov	eax, dword ptr [edx]
 807cb58:      	mov	dword ptr [esp], eax
 807cb5b:      	call	0x804e580 <CActiveSkillFormula::BreakSkillBlock(unsigned char, unsigned short*, unsigned short, unsigned char, st_SkillVariables*, unsigned short, unsigned char)>
 807cb60:      	test	al, al
 807cb62:      	je	0x807cdd0 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1260>
 807cb68:      	movzx	ecx, word ptr [ebp - 0x12]
 807cb6c:      	test	cx, cx
 807cb6f:      	je	0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>
 807cb75:      	cmp	byte ptr [edi + 0x28], 0x0
 807cb79:      	jne	0x807cb9b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x102b>
 807cb7b:      	cmp	byte ptr [ebp - 0xc8], 0x2
 807cb82:      	ja	0x807cb9b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x102b>
 807cb84:      	movzx	eax, word ptr [ebp - 0xd0]
 807cb8b:      	cmp	ax, 0x64
 807cb8f:      	jle	0x807ce58 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x12e8>
 807cb95:      	mov	word ptr [ebp - 0x12], 0x0
 807cb9b:      	cmp	byte ptr [ebp - 0xd], 0x0
 807cb9f:      	je	0x807d0db <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x156b>
 807cba5:      	movzx	eax, byte ptr [ebp - 0x11a1]
 807cbac:      	movzx	ebx, word ptr [ebp - 0x12]
 807cbb0:      	movzx	ecx, word ptr [ebp + 2*eax - 0x14c]
 807cbb8:      	mov	esi, eax
 807cbba:      	movzx	edx, bx
 807cbbd:      	movzx	eax, cx
 807cbc0:      	add	eax, edx
 807cbc2:      	cmp	eax, 0x10000
 807cbc7:      	setl	al
 807cbca:      	movzx	ax, al
 807cbce:      	sub	eax, 0x1
 807cbd1:      	lea	edx, [ecx + ebx]
 807cbd4:      	or	edx, eax
 807cbd6:      	cmp	byte ptr [ebp - 0x1193], 0x3
 807cbdd:      	je	0x807d0a8 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1538>
 807cbe3:      	cmp	byte ptr [ebp - 0x1193], 0x4
 807cbea:      	je	0x807d05e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x14ee>
 807cbf0:      	cmp	byte ptr [ebp - 0x1193], 0x2
 807cbf7:      	jbe	0x807d01d <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x14ad>
 807cbfd:      	movzx	ecx, word ptr [ebp - 0x10]
 807cc01:      	test	cx, cx
 807cc04:      	je	0x807cc5b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10eb>
 807cc06:      	cmp	byte ptr [ebp - 0x11a1], 0xa
 807cc0d:      	je	0x807d229 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x16b9>
 807cc13:      	movzx	eax, byte ptr [ebp - 0x11a1]
 807cc1a:      	movzx	edx, word ptr [ebp + 2*eax - 0x14c]
 807cc22:      	mov	ebx, eax
 807cc24:      	mov	eax, ecx
 807cc26:      	mov	ecx, edx
 807cc28:      	sub	cx, ax
 807cc2b:      	cmp	dx, ax
 807cc2e:      	sbb	eax, eax
 807cc30:      	not	eax
 807cc32:      	and	ecx, eax
 807cc34:      	cmp	byte ptr [ebp - 0x1193], 0x3
 807cc3b:      	je	0x807d1f8 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1688>
 807cc41:      	cmp	byte ptr [ebp - 0x1193], 0x4
 807cc48:      	je	0x807d1b0 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1640>
 807cc4e:      	cmp	byte ptr [ebp - 0x1193], 0x2
 807cc55:      	jbe	0x807d171 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1601>
 807cc5b:      	cmp	byte ptr [ebp - 0x11a2], 0x0
 807cc62:      	mov	byte ptr [ebp - 0x1198], 0x0
 807cc69:      	jne	0x807cd02 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1192>
 807cc6f:      	cmp	byte ptr [edi + 0x28], 0x0
 807cc73:      	jne	0x807c66e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xafe>
 807cc79:      	cmp	byte ptr [ebp - 0x116d], 0x4
 807cc80:      	jne	0x807c66e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xafe>
 807cc86:      	cmp	word ptr [ebp - 0x10], 0x0
 807cc8b:      	je	0x807cc9a <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x112a>
 807cc8d:      	cmp	byte ptr [ebp - 0x11a1], 0xa
 807cc94:      	je	0x807c66e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xafe>
 807cc9a:      	mov	ecx, dword ptr [ebp - 0x11a8]
 807cca0:      	mov	eax, dword ptr [ebp - 0x11b0]
 807cca6:      	mov	edx, dword ptr [ebp - 0x11ac]
 807ccac:      	mov	dword ptr [esp + 0x24], 0x0
 807ccb4:      	mov	dword ptr [esp + 0x20], ecx
 807ccb8:      	mov	ecx, dword ptr [ebp - 0x11c8]
 807ccbe:      	mov	dword ptr [esp + 0x1c], eax
 807ccc2:      	mov	eax, dword ptr [ebp - 0x11c0]
 807ccc8:      	mov	dword ptr [esp + 0x18], edx
 807cccc:      	mov	edx, dword ptr [ebp - 0x1180]
 807ccd2:      	mov	dword ptr [esp + 0x14], ecx
 807ccd6:      	mov	ecx, dword ptr [ebp - 0x11bc]
 807ccdc:      	mov	dword ptr [esp + 0x10], eax
 807cce0:      	mov	eax, dword ptr [ebp - 0x11b8]
 807cce6:      	mov	dword ptr [esp + 0xc], edx
 807ccea:      	mov	edx, dword ptr [ebp + 0x8]
 807cced:      	mov	dword ptr [esp + 0x8], ecx
 807ccf1:      	mov	dword ptr [esp + 0x4], eax
 807ccf5:      	mov	dword ptr [esp], edx
 807ccf8:      	call	0x807a2a0 <CSkillDriver::ApplyDamage(unsigned short, unsigned char, unsigned int, unsigned char, unsigned short, unsigned char, unsigned char, unsigned short, unsigned short)>
 807ccfd:      	jmp	0x807c66e <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xafe>
 807cd02:      	lea	eax, [ebp - 0xc4]
 807cd08:      	mov	edx, dword ptr [ebp - 0x11c4]
 807cd0e:      	mov	dword ptr [esp + 0x20], eax
 807cd12:      	movzx	eax, byte ptr [ebp - 0xa8]
 807cd19:      	mov	ecx, dword ptr [ebp - 0x11a0]
 807cd1f:      	movzx	ebx, byte ptr [ebp - 0x11a2]
 807cd26:      	mov	dword ptr [esp + 0x18], edx
 807cd2a:      	mov	edx, dword ptr [ebp - 0x11ac]
 807cd30:      	mov	dword ptr [esp + 0x1c], eax
 807cd34:      	mov	eax, dword ptr [ebp - 0x11a8]
 807cd3a:      	mov	dword ptr [esp + 0x10], ecx
 807cd3e:      	mov	ecx, dword ptr [ebp - 0x11c8]
 807cd44:      	mov	dword ptr [esp + 0x24], 0x0
 807cd4c:      	mov	dword ptr [esp + 0x14], ebx
 807cd50:      	mov	dword ptr [esp + 0xc], eax
 807cd54:      	mov	eax, dword ptr [ebp + 0x8]
 807cd57:      	mov	dword ptr [esp + 0x8], edx
 807cd5b:      	mov	dword ptr [esp + 0x4], ecx
 807cd5f:      	mov	dword ptr [esp], eax
 807cd62:      	call	0x807acb0 <CSkillDriver::ApplySkillEffectiveTime(unsigned short, unsigned char, unsigned short, unsigned int, unsigned char, unsigned char, unsigned char, unsigned short*, bool)>
 807cd67:      	movzx	eax, byte ptr [ebp - 0xa8]
 807cd6e:      	lea	edx, [ebp - 0xc4]
 807cd74:      	mov	ecx, dword ptr [ebp - 0x11c4]
 807cd7a:      	mov	dword ptr [esp + 0x20], edx
 807cd7e:      	mov	edx, dword ptr [ebp - 0x11a8]
 807cd84:      	mov	dword ptr [esp + 0x24], 0x0
 807cd8c:      	mov	dword ptr [esp + 0x1c], eax
 807cd90:      	mov	eax, dword ptr [ebp - 0x11a0]
 807cd96:      	mov	dword ptr [esp + 0x18], ecx
 807cd9a:      	mov	ecx, dword ptr [ebp - 0x11ac]
 807cda0:      	mov	dword ptr [esp + 0xc], edx
 807cda4:      	mov	edx, dword ptr [ebp + 0x8]
 807cda7:      	mov	dword ptr [esp + 0x14], ebx
 807cdab:      	mov	dword ptr [esp + 0x10], eax
 807cdaf:      	mov	eax, dword ptr [ebp - 0x11c8]
 807cdb5:      	mov	dword ptr [esp + 0x8], ecx
 807cdb9:      	mov	dword ptr [esp], edx
 807cdbc:      	mov	dword ptr [esp + 0x4], eax
 807cdc0:      	call	0x807acb0 <CSkillDriver::ApplySkillEffectiveTime(unsigned short, unsigned char, unsigned short, unsigned int, unsigned char, unsigned char, unsigned char, unsigned short*, bool)>
 807cdc5:      	mov	byte ptr [ebp - 0x1198], al
 807cdcb:      	jmp	0x807cc6f <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10ff>
 807cdd0:      	mov	word ptr [ebp - 0x10], 0x0
 807cdd6:      	mov	byte ptr [ebp - 0x119b], 0xe
 807cddd:      	mov	byte ptr [ebp - 0x1198], 0x0
 807cde4:      	jmp	0x807cc6f <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10ff>
 807cde9:      	imul	ecx, dword ptr [ebp - 0x11c8], 0x1da90
 807cdf3:      	movzx	eax, bl
 807cdf6:      	imul	eax, eax, 0x554
 807cdfc:      	mov	edx, ecx
 807cdfe:      	add	edx, dword ptr [0x91005dc]
 807ce04:      	lea	edx, [eax + edx]
 807ce07:      	cmp	byte ptr [edx + 0x534], 0x0
 807ce0e:      	je	0x807ce25 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x12b5>
 807ce10:      	mov	eax, dword ptr [0x91005f4]
 807ce15:      	mov	dword ptr [edx + 0x538], eax
 807ce1b:      	cmp	byte ptr [edi + 0x29], 0xa
 807ce1f:      	jne	0x807cb0b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf9b>
 807ce25:      	movzx	eax, byte ptr [ebp - 0xc8]
 807ce2c:      	add	ecx, dword ptr [0x91005dc]
 807ce32:      	imul	eax, eax, 0x554
 807ce38:      	lea	edx, [eax + ecx]
 807ce3b:      	cmp	byte ptr [edx + 0x5a4], 0x0
 807ce42:      	je	0x807cb0b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf9b>
 807ce48:      	mov	eax, dword ptr [0x91005f4]
 807ce4d:      	mov	dword ptr [edx + 0x5a8], eax
 807ce53:      	jmp	0x807cb0b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf9b>
 807ce58:      	test	ax, ax
 807ce5b:      	je	0x807cb9b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x102b>
 807ce61:      	movsx	edx, ax
 807ce64:      	mov	eax, 0x64
 807ce69:      	sub	eax, edx
 807ce6b:      	push	eax
 807ce6c:      	movzx	eax, cx
 807ce6f:      	fild	dword ptr [esp]
 807ce72:      	fdiv	dword ptr [0x8127bc0]
 807ce78:      	fnstcw	word ptr [ebp - 0x115e]
 807ce7e:      	mov	dword ptr [esp], eax
 807ce81:      	movzx	eax, word ptr [ebp - 0x115e]
 807ce88:      	mov	ah, 0xc
 807ce8a:      	mov	word ptr [ebp - 0x1160], ax
 807ce91:      	fild	dword ptr [esp]
 807ce94:      	add	esp, 0x4
 807ce97:      	fmulp	st(1), st
 807ce99:      	fldcw	word ptr [ebp - 0x1160]
 807ce9f:      	fistp	dword ptr [ebp - 0x1164]
 807cea5:      	fldcw	word ptr [ebp - 0x115e]
 807ceab:      	mov	eax, dword ptr [ebp - 0x1164]
 807ceb1:      	mov	word ptr [ebp - 0x12], ax
 807ceb5:      	jmp	0x807cb9b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x102b>
 807ceba:      	mov	dword ptr [ebp - 0x11a0], 0x0
 807cec4:      	jmp	0x807cb01 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf91>
 807cec9:      	cmp	byte ptr [ebp - 0xc8], 0x3
 807ced0:      	je	0x807cf19 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x13a9>
 807ced2:      	movzx	ebx, byte ptr [ebp - 0xc8]
 807ced9:      	cmp	bl, 0x2
 807cedc:      	ja	0x807cb0b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf9b>
 807cee2:      	jmp	0x807cb01 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf91>
 807cee7:      	imul	ecx, dword ptr [ebp - 0x11cc], 0x1da90
 807cef1:      	mov	edx, dword ptr [0x91005dc]
 807cef7:      	mov	eax, dword ptr [0x91005f4]
 807cefc:      	mov	dword ptr [ecx + edx + 0x18b0c], esi
 807cf03:      	mov	dword ptr [ecx + edx + 0x1d874], eax
 807cf0a:      	jmp	0x807c317 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x7a7>
 807cf0f:      	mov	esi, 0x5
 807cf14:      	jmp	0x807bca7 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x137>
 807cf19:      	cmp	byte ptr [edi + 0x29], 0xa
 807cf1d:      	jne	0x807cb0b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0xf9b>
 807cf23:      	imul	ecx, dword ptr [ebp - 0x11c8], 0x1da90
 807cf2d:      	mov	edx, ecx
 807cf2f:      	add	edx, dword ptr [0x91005dc]
 807cf35:      	cmp	byte ptr [edx + 0x18a48], 0x0
 807cf3c:      	je	0x807cf4f <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x13df>
 807cf3e:      	mov	eax, dword ptr [0x91005f4]
 807cf43:      	mov	dword ptr [edx + 0x18a4c], eax
 807cf49:      	cmp	byte ptr [edi + 0x29], 0xa
 807cf4d:      	jne	0x807ced2 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1362>
 807cf4f:      	mov	edx, ecx
 807cf51:      	add	edx, dword ptr [0x91005dc]
 807cf57:      	cmp	byte ptr [edx + 0x18ab8], 0x0
 807cf5e:      	je	0x807ced2 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1362>
 807cf64:      	mov	eax, dword ptr [0x91005f4]
 807cf69:      	mov	dword ptr [edx + 0x18abc], eax
 807cf6f:      	jmp	0x807ced2 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1362>
 807cf74:      	mov	ecx, dword ptr [ebp - 0x11a8]
 807cf7a:      	movzx	eax, word ptr [ebp - 0x1192]
 807cf81:      	movzx	edx, byte ptr [ecx + 0x825c000]
 807cf88:      	imul	eax, eax, 0x524
 807cf8e:      	imul	edx, edx, 0x2ba25c
 807cf94:      	add	edx, dword ptr [0x91005e0]
 807cf9a:      	lea	eax, [eax + edx + 0x10e410]
 807cfa1:      	mov	dword ptr [esp], eax
 807cfa4:      	call	0x80c10c0 <XMOB::chkPrecondSkillToBeApplied()>
 807cfa9:      	jmp	0x807c166 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x5f6>
 807cfae:      	movzx	eax, word ptr [ebp - 0x1192]
 807cfb5:      	imul	eax, eax, 0x1da90
 807cfbb:      	add	eax, dword ptr [0x91005dc]
 807cfc1:      	add	eax, 0x6c
 807cfc4:      	mov	dword ptr [esp], eax
 807cfc7:      	call	0x809a570 <XHERO::chkPrecondSkillToBeApplied()>
 807cfcc:      	jmp	0x807c166 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x5f6>
 807cfd1:      	cmp	byte ptr [edi + 0x27], 0x0
 807cfd5:      	je	0x807c0c9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x559>
 807cfdb:      	cmp	byte ptr [edi + 0x28], 0x0
 807cfdf:      	nop
 807cfe0:      	je	0x807d00a <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x149a>
 807cfe2:      	mov	byte ptr [0x8247804], 0x0
 807cfe9:      	mov	byte ptr [0x8247806], 0x0
 807cff0:      	jmp	0x807c0c9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x559>
 807cff5:      	mov	eax, dword ptr [edi + 0x1f]
 807cff8:      	mov	dword ptr [0x8247801], eax
 807cffd:      	mov	eax, dword ptr [edi + 0x23]
 807d000:      	mov	dword ptr [0x8247805], eax
 807d005:      	jmp	0x807c0c9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x559>
 807d00a:      	mov	byte ptr [0x8247804], 0x1
 807d011:      	mov	byte ptr [0x8247806], 0x1
 807d018:      	jmp	0x807c0c9 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x559>
 807d01d:      	movzx	eax, dx
 807d020:      	mov	edx, esi
 807d022:      	mov	dword ptr [esp + 0x8], eax
 807d026:      	movzx	eax, dl
 807d029:      	movzx	edx, word ptr [ebp - 0x1192]
 807d030:      	mov	dword ptr [esp + 0x4], eax
 807d034:      	imul	eax, dword ptr [ebp - 0x1190], 0x554
 807d03e:      	imul	edx, edx, 0x1da90
 807d044:      	add	edx, dword ptr [0x91005dc]
 807d04a:      	lea	eax, [eax + edx + 0x280]
 807d051:      	mov	dword ptr [esp], eax
 807d054:      	call	0x80931c0 <XBATTLE_HENCH::SetAsyncSTS(unsigned char, unsigned short)>
 807d059:      	jmp	0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>
 807d05e:      	mov	ecx, dword ptr [ebp - 0x11a8]
 807d064:      	movzx	eax, dx
 807d067:      	mov	edx, esi
 807d069:      	mov	dword ptr [esp + 0x8], eax
 807d06d:      	movzx	eax, dl
 807d070:      	mov	dword ptr [esp + 0x4], eax
 807d074:      	movzx	eax, word ptr [ebp - 0x1192]
 807d07b:      	movzx	edx, byte ptr [ecx + 0x825c000]
 807d082:      	imul	eax, eax, 0x524
 807d088:      	imul	edx, edx, 0x2ba25c
 807d08e:      	add	edx, dword ptr [0x91005e0]
 807d094:      	lea	eax, [eax + edx + 0x10e410]
 807d09b:      	mov	dword ptr [esp], eax
 807d09e:      	call	0x80c1280 <XMOB::SetAsyncSTS(unsigned char, unsigned short)>
 807d0a3:      	jmp	0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>
 807d0a8:      	movzx	eax, dx
 807d0ab:      	mov	ecx, esi
 807d0ad:      	mov	dword ptr [esp + 0x8], eax
 807d0b1:      	movzx	eax, cl
 807d0b4:      	mov	dword ptr [esp + 0x4], eax
 807d0b8:      	movzx	eax, word ptr [ebp - 0x1192]
 807d0bf:      	imul	eax, eax, 0x1da90
 807d0c5:      	add	eax, dword ptr [0x91005dc]
 807d0cb:      	add	eax, 0x6c
 807d0ce:      	mov	dword ptr [esp], eax
 807d0d1:      	call	0x809c720 <XHERO::SetAsyncSTS(unsigned char, unsigned short)>
 807d0d6:      	jmp	0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>
 807d0db:      	movzx	eax, byte ptr [ebp - 0x11a1]
 807d0e2:      	movzx	ebx, word ptr [ebp - 0x12]
 807d0e6:      	movzx	ecx, word ptr [ebp + 2*eax - 0xc4]
 807d0ee:      	mov	esi, eax
 807d0f0:      	movzx	edx, bx
 807d0f3:      	movzx	eax, cx
 807d0f6:      	add	eax, edx
 807d0f8:      	cmp	eax, 0x10000
 807d0fd:      	setl	al
 807d100:      	movzx	ax, al
 807d104:      	sub	eax, 0x1
 807d107:      	lea	edx, [ecx + ebx]
 807d10a:      	or	edx, eax
 807d10c:      	cmp	byte ptr [ebp - 0x1197], 0x3
 807d113:      	je	0x807d2c3 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1753>
 807d119:      	cmp	byte ptr [ebp - 0x1197], 0x4
 807d120:      	je	0x807d297 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1727>
 807d126:      	cmp	byte ptr [ebp - 0x1197], 0x2
 807d12d:      	ja	0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>
 807d133:      	movzx	eax, dx
 807d136:      	mov	edx, esi
 807d138:      	mov	dword ptr [esp + 0x8], eax
 807d13c:      	movzx	eax, dl
 807d13f:      	mov	dword ptr [esp + 0x4], eax
 807d143:      	imul	edx, dword ptr [ebp - 0x11cc], 0x1da90
 807d14d:      	imul	eax, dword ptr [ebp - 0x118c], 0x554
 807d157:      	add	edx, dword ptr [0x91005dc]
 807d15d:      	lea	eax, [eax + edx + 0x280]
 807d164:      	mov	dword ptr [esp], eax
 807d167:      	call	0x80931c0 <XBATTLE_HENCH::SetAsyncSTS(unsigned char, unsigned short)>
 807d16c:      	jmp	0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>
 807d171:      	movzx	edx, word ptr [ebp - 0x1192]
 807d178:      	movzx	eax, cx
 807d17b:      	mov	dword ptr [esp + 0x8], eax
 807d17f:      	movzx	eax, bl
 807d182:      	mov	dword ptr [esp + 0x4], eax
 807d186:      	imul	eax, dword ptr [ebp - 0x1190], 0x554
 807d190:      	imul	edx, edx, 0x1da90
 807d196:      	add	edx, dword ptr [0x91005dc]
 807d19c:      	lea	eax, [eax + edx + 0x280]
 807d1a3:      	mov	dword ptr [esp], eax
 807d1a6:      	call	0x80931c0 <XBATTLE_HENCH::SetAsyncSTS(unsigned char, unsigned short)>
 807d1ab:      	jmp	0x807cc5b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10eb>
 807d1b0:      	movzx	eax, cx
 807d1b3:      	mov	ecx, dword ptr [ebp - 0x11a8]
 807d1b9:      	mov	dword ptr [esp + 0x8], eax
 807d1bd:      	movzx	eax, bl
 807d1c0:      	mov	dword ptr [esp + 0x4], eax
 807d1c4:      	movzx	eax, word ptr [ebp - 0x1192]
 807d1cb:      	movzx	edx, byte ptr [ecx + 0x825c000]
 807d1d2:      	imul	eax, eax, 0x524
 807d1d8:      	imul	edx, edx, 0x2ba25c
 807d1de:      	add	edx, dword ptr [0x91005e0]
 807d1e4:      	lea	eax, [eax + edx + 0x10e410]
 807d1eb:      	mov	dword ptr [esp], eax
 807d1ee:      	call	0x80c1280 <XMOB::SetAsyncSTS(unsigned char, unsigned short)>
 807d1f3:      	jmp	0x807cc5b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10eb>
 807d1f8:      	movzx	eax, cx
 807d1fb:      	mov	dword ptr [esp + 0x8], eax
 807d1ff:      	movzx	eax, bl
 807d202:      	mov	dword ptr [esp + 0x4], eax
 807d206:      	movzx	eax, word ptr [ebp - 0x1192]
 807d20d:      	imul	eax, eax, 0x1da90
 807d213:      	add	eax, dword ptr [0x91005dc]
 807d219:      	add	eax, 0x6c
 807d21c:      	mov	dword ptr [esp], eax
 807d21f:      	call	0x809c720 <XHERO::SetAsyncSTS(unsigned char, unsigned short)>
 807d224:      	jmp	0x807cc5b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10eb>
 807d229:      	movzx	eax, cx
 807d22c:      	mov	edx, dword ptr [ebp - 0x11ac]
 807d232:      	mov	ecx, dword ptr [ebp - 0x11a8]
 807d238:      	mov	dword ptr [esp + 0x24], eax
 807d23c:      	mov	eax, dword ptr [ebp - 0x11b0]
 807d242:      	mov	dword ptr [esp + 0x18], edx
 807d246:      	mov	edx, dword ptr [ebp - 0x1180]
 807d24c:      	mov	dword ptr [esp + 0x20], ecx
 807d250:      	mov	ecx, dword ptr [ebp - 0x11c8]
 807d256:      	mov	dword ptr [esp + 0x1c], eax
 807d25a:      	mov	eax, dword ptr [ebp - 0x11c0]
 807d260:      	mov	dword ptr [esp + 0xc], edx
 807d264:      	mov	edx, dword ptr [ebp + 0x8]
 807d267:      	mov	dword ptr [esp + 0x14], ecx
 807d26b:      	mov	ecx, dword ptr [ebp - 0x11bc]
 807d271:      	mov	dword ptr [esp + 0x10], eax
 807d275:      	mov	eax, dword ptr [ebp - 0x11b8]
 807d27b:      	mov	dword ptr [esp], edx
 807d27e:      	mov	dword ptr [esp + 0x8], ecx
 807d282:      	mov	dword ptr [esp + 0x4], eax
 807d286:      	call	0x807a2a0 <CSkillDriver::ApplyDamage(unsigned short, unsigned char, unsigned int, unsigned char, unsigned short, unsigned char, unsigned char, unsigned short, unsigned short)>
 807d28b:      	mov	word ptr [ebp - 0x119a], ax
 807d292:      	jmp	0x807cc5b <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x10eb>
 807d297:      	mov	ecx, dword ptr [ebp - 0x1188]
 807d29d:      	movzx	eax, dx
 807d2a0:      	mov	edx, esi
 807d2a2:      	mov	dword ptr [esp + 0x8], eax
 807d2a6:      	movzx	eax, dl
 807d2a9:      	mov	dword ptr [esp + 0x4], eax
 807d2ad:      	imul	eax, dword ptr [ebp - 0x11cc], 0x524
 807d2b7:      	movzx	edx, byte ptr [ecx + 0x825c000]
 807d2be:      	jmp	0x807d088 <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x1518>
 807d2c3:      	movzx	eax, dx
 807d2c6:      	mov	ecx, esi
 807d2c8:      	mov	dword ptr [esp + 0x8], eax
 807d2cc:      	movzx	eax, cl
 807d2cf:      	mov	dword ptr [esp + 0x4], eax
 807d2d3:      	imul	eax, dword ptr [ebp - 0x11cc], 0x1da90
 807d2dd:      	add	eax, dword ptr [0x91005dc]
 807d2e3:      	add	eax, 0x6c
 807d2e6:      	mov	dword ptr [esp], eax
 807d2e9:      	call	0x809c720 <XHERO::SetAsyncSTS(unsigned char, unsigned short)>
 807d2ee:      	jmp	0x807cbfd <CSkillDriver::CallSkill(unsigned char, unsigned short*, st_CreatureBaseInfo, st_CreatureBaseInfo, bool)+0x108d>
 807d2f3:      	nop
 807d2f4:      	nop
 807d2f5:      	nop
 807d2f6:      	nop
 807d2f7:      	nop
 807d2f8:      	nop
 807d2f9:      	nop
 807d2fa:      	nop
 807d2fb:      	nop
 807d2fc:      	nop
 807d2fd:      	nop
 807d2fe:      	nop
 807d2ff:      	nop

