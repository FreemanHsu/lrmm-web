080c2b70 <XMOB::Move(unsigned char, unsigned char)>:
 80c2b70:      	push	ebp
 80c2b71:      	mov	ebp, esp
 80c2b73:      	push	ebx
 80c2b74:      	sub	esp, 0x24
 80c2b77:      	mov	ebx, dword ptr [ebp + 0x8]
 80c2b7a:      	movzx	edx, byte ptr [ebp + 0xc]
 80c2b7e:      	movzx	ecx, byte ptr [ebp + 0x10]
 80c2b82:      	cmp	byte ptr [ebx + 0x4cb], dl
 80c2b88:      	je	0x80c2bb1 <XMOB::Move(unsigned char, unsigned char)+0x41>
 80c2b8a:      	cmp	byte ptr [ebx + 0x4c8], 0x0
 80c2b91:      	je	0x80c2bc4 <XMOB::Move(unsigned char, unsigned char)+0x54>
 80c2b93:      	mov	byte ptr [ebx + 0x4c9], 0x1
 80c2b9a:      	mov	eax, 0x1
 80c2b9f:      	mov	byte ptr [ebx + 0x4cf], dl
 80c2ba5:      	mov	byte ptr [ebx + 0x4d0], cl
 80c2bab:      	add	esp, 0x24
 80c2bae:      	pop	ebx
 80c2baf:      	pop	ebp
 80c2bb0:      	ret
 80c2bb1:      	xor	eax, eax
 80c2bb3:      	cmp	byte ptr [ebx + 0x4cc], cl
 80c2bb9:      	je	0x80c2bab <XMOB::Move(unsigned char, unsigned char)+0x3b>
 80c2bbb:      	cmp	byte ptr [ebx + 0x4c8], 0x0
 80c2bc2:      	jne	0x80c2b93 <XMOB::Move(unsigned char, unsigned char)+0x23>
 80c2bc4:      	movzx	eax, byte ptr [ebx + 0x50]
 80c2bc8:      	mov	byte ptr [ebx + 0x4cd], dl
 80c2bce:      	mov	byte ptr [ebx + 0x4ce], cl
 80c2bd4:      	mov	byte ptr [ebx + 0x4d3], 0x0
 80c2bdb:      	mov	byte ptr [ebx + 0x4d4], al
 80c2be1:      	mov	eax, dword ptr [0x91005f4]
 80c2be6:      	mov	byte ptr [ebx + 0x4c8], 0x1
 80c2bed:      	mov	byte ptr [ebx + 0x4c9], 0x0
 80c2bf4:      	mov	dword ptr [ebx + 0x4e0], eax
 80c2bfa:      	mov	dword ptr [esp + 0x20], eax
 80c2bfe:      	movzx	eax, cl
 80c2c01:      	mov	dword ptr [esp + 0x1c], eax
 80c2c05:      	movzx	eax, dl
 80c2c08:      	mov	dword ptr [esp + 0x18], eax
 80c2c0c:      	movzx	eax, byte ptr [ebx + 0x4cc]
 80c2c13:      	mov	dword ptr [esp + 0x14], eax
 80c2c17:      	movzx	eax, byte ptr [ebx + 0x4cb]
 80c2c1e:      	mov	dword ptr [esp + 0x10], eax
 80c2c22:      	movzx	eax, byte ptr [ebx + 0x4d4]
 80c2c29:      	mov	dword ptr [esp + 0xc], eax
 80c2c2d:      	movzx	eax, word ptr [ebx]
 80c2c30:      	mov	dword ptr [esp + 0x4], 0x4
 80c2c38:      	mov	dword ptr [esp], 0x8252a20
 80c2c3f:      	mov	dword ptr [esp + 0x8], eax
 80c2c43:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c2c48:      	mov	dword ptr [esp + 0x18], 0x2
 80c2c50:      	mov	dword ptr [esp + 0x14], 0x2
 80c2c58:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c2c60:      	movzx	eax, byte ptr [ebx + 0x4d8]
 80c2c67:      	mov	dword ptr [esp + 0xc], eax
 80c2c6b:      	movzx	eax, byte ptr [ebx + 0x4d7]
 80c2c72:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c2c7a:      	mov	dword ptr [esp + 0x8], eax
 80c2c7e:      	mov	eax, dword ptr [ebx + 0x4c4]
 80c2c84:      	mov	dword ptr [esp], eax
 80c2c87:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c2c8c:      	add	esp, 0x24
 80c2c8f:      	mov	eax, 0x1
 80c2c94:      	pop	ebx
 80c2c95:      	pop	ebp
 80c2c96:      	ret
 80c2c97:      	nop
 80c2c98:      	nop
 80c2c99:      	lea	esi, [esi + eiz]

