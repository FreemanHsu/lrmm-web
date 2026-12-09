080ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>:
 80ce5e0:      	push	ebp
 80ce5e1:      	mov	ebp, esp
 80ce5e3:      	push	ebx
 80ce5e4:      	sub	esp, 0x24
 80ce5e7:      	movzx	eax, byte ptr [ebp + 0xc]
 80ce5eb:      	mov	ebx, dword ptr [ebp + 0x8]
 80ce5ee:      	shl	eax, 0xd
 80ce5f1:      	or	ax, word ptr [ebp + 0x10]
 80ce5f5:      	mov	dword ptr [esp], ebx
 80ce5f8:      	mov	word ptr [ebp - 0xf], ax
 80ce5fc:      	mov	eax, dword ptr [ebp + 0x14]
 80ce5ff:      	mov	byte ptr [ebp - 0xd], al
 80ce602:      	mov	eax, dword ptr [ebp + 0x18]
 80ce605:      	mov	byte ptr [ebp - 0xc], al
 80ce608:      	mov	eax, dword ptr [ebp + 0x1c]
 80ce60b:      	mov	byte ptr [ebp - 0xb], al
 80ce60e:      	mov	eax, dword ptr [ebp + 0x20]
 80ce611:      	mov	byte ptr [ebp - 0xa], al
 80ce614:      	mov	eax, dword ptr [ebp + 0x24]
 80ce617:      	mov	byte ptr [ebp - 0x9], al
 80ce61a:      	mov	eax, dword ptr [ebp + 0x28]
 80ce61d:      	mov	dword ptr [ebp - 0x8], eax
 80ce620:      	call	0x80cc790 <XPACKET::Clean()>
 80ce625:      	mov	dword ptr [esp], ebx
 80ce628:      	mov	dword ptr [esp + 0x4], 0x78
 80ce630:      	call	0x80cc7d0 <XPACKET::AddByte(unsigned char)>
 80ce635:      	lea	eax, [ebp - 0xf]
 80ce638:      	mov	dword ptr [esp], ebx
 80ce63b:      	mov	dword ptr [esp + 0x8], 0xb
 80ce643:      	mov	dword ptr [esp + 0x4], eax
 80ce647:      	call	0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>
 80ce64c:      	add	esp, 0x24
 80ce64f:      	pop	ebx
 80ce650:      	pop	ebp
 80ce651:      	ret
 80ce652:      	lea	esi, [esi + eiz]
 80ce659:      	lea	edi, [edi + eiz]

