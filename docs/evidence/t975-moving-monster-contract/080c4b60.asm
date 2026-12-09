080c4b60 <XMOB::ComPathMover()>:
 80c4b60:      	push	ebp
 80c4b61:      	mov	ebp, esp
 80c4b63:      	sub	esp, 0x38
 80c4b66:      	mov	dword ptr [ebp - 0xc], ebx
 80c4b69:      	mov	ebx, dword ptr [ebp + 0x8]
 80c4b6c:      	mov	dword ptr [ebp - 0x8], esi
 80c4b6f:      	mov	dword ptr [ebp - 0x4], edi
 80c4b72:      	cmp	byte ptr [ebx + 0x4c8], 0x0
 80c4b79:      	je	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4b7f:      	cmp	byte ptr [ebx + 0x4d5], 0x0
 80c4b86:      	je	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4b8c:      	movzx	edx, byte ptr [ebx + 0x4d6]
 80c4b93:      	add	dl, byte ptr [ebx + 0x4d4]
 80c4b99:      	add	dl, byte ptr [ebx + 0x4d3]
 80c4b9f:      	cmp	dl, byte ptr [ebx + 0x4d5]
 80c4ba5:      	mov	byte ptr [ebx + 0x4d6], dl
 80c4bab:      	jb	0x80c4cc1 <XMOB::ComPathMover()+0x161>
 80c4bb1:      	mov	eax, dword ptr [0x91005f4]
 80c4bb6:      	sub	dl, byte ptr [ebx + 0x4d5]
 80c4bbc:      	mov	byte ptr [ebx + 0x4d6], 0x0
 80c4bc3:      	mov	dword ptr [ebx + 0x4e0], eax
 80c4bc9:      	movzx	eax, byte ptr [ebx + 0x4d1]
 80c4bd0:      	mov	byte ptr [ebx + 0x4d3], dl
 80c4bd6:      	mov	byte ptr [ebx + 0x4cb], al
 80c4bdc:      	movzx	eax, byte ptr [ebx + 0x4d2]
 80c4be3:      	mov	byte ptr [ebx + 0x4cc], al
 80c4be9:      	movzx	eax, byte ptr [ebx + 0x4cd]
 80c4bf0:      	cmp	al, byte ptr [ebx + 0x4cb]
 80c4bf6:      	je	0x80c4cde <XMOB::ComPathMover()+0x17e>
 80c4bfc:      	cmp	byte ptr [ebx + 0x4c9], 0x0
 80c4c03:      	jne	0x80c4cf1 <XMOB::ComPathMover()+0x191>
 80c4c09:      	movzx	edx, byte ptr [ebx + 0x4cb]
 80c4c10:      	movzx	eax, byte ptr [ebx + 0x4cc]
 80c4c17:      	movzx	ecx, byte ptr [ebx + 0x4d7]
 80c4c1e:      	shr	dl, 0x3
 80c4c21:      	shr	al, 0x3
 80c4c24:      	cmp	cl, dl
 80c4c26:      	je	0x80c4cd0 <XMOB::ComPathMover()+0x170>
 80c4c2c:      	movzx	eax, al
 80c4c2f:      	mov	dword ptr [esp + 0x18], eax
 80c4c33:      	movzx	eax, dl
 80c4c36:      	mov	dword ptr [esp + 0x14], eax
 80c4c3a:      	movzx	eax, byte ptr [ebx + 0x4d8]
 80c4c41:      	mov	dword ptr [esp + 0x10], eax
 80c4c45:      	movzx	eax, cl
 80c4c48:      	mov	dword ptr [esp + 0xc], eax
 80c4c4c:      	movzx	eax, word ptr [ebx]
 80c4c4f:      	mov	dword ptr [esp + 0x4], 0x4
 80c4c57:      	mov	dword ptr [esp + 0x8], eax
 80c4c5b:      	mov	eax, dword ptr [ebx + 0x4c4]
 80c4c61:      	mov	dword ptr [esp], eax
 80c4c64:      	call	0x80d7db0 <X_ZONE::MoveSubZone(unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char)>
 80c4c69:      	cmp	byte ptr [ebx + 0x4c9], 0x0
 80c4c70:      	je	0x80c4d00 <XMOB::ComPathMover()+0x1a0>
 80c4c76:      	movzx	eax, byte ptr [ebx + 0x4cf]
 80c4c7d:      	movzx	edx, byte ptr [ebx + 0x4d0]
 80c4c84:      	cmp	byte ptr [ebx + 0x4cb], al
 80c4c8a:      	mov	edi, eax
 80c4c8c:      	mov	esi, edx
 80c4c8e:      	je	0x80c4d51 <XMOB::ComPathMover()+0x1f1>
 80c4c94:      	cmp	byte ptr [ebx + 0x4c8], 0x0
 80c4c9b:      	je	0x80c4d62 <XMOB::ComPathMover()+0x202>
 80c4ca1:      	mov	byte ptr [ebx + 0x4c9], 0x1
 80c4ca8:      	mov	byte ptr [ebx + 0x4cf], al
 80c4cae:      	mov	byte ptr [ebx + 0x4d0], dl
 80c4cb4:      	mov	ebx, dword ptr [ebp - 0xc]
 80c4cb7:      	mov	esi, dword ptr [ebp - 0x8]
 80c4cba:      	mov	edi, dword ptr [ebp - 0x4]
 80c4cbd:      	mov	esp, ebp
 80c4cbf:      	pop	ebp
 80c4cc0:      	ret
 80c4cc1:      	mov	byte ptr [ebx + 0x4d3], 0x0
 80c4cc8:      	jmp	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4cca:      	lea	esi, [esi]
 80c4cd0:      	cmp	byte ptr [ebx + 0x4d8], al
 80c4cd6:      	jne	0x80c4c2c <XMOB::ComPathMover()+0xcc>
 80c4cdc:      	jmp	0x80c4c69 <XMOB::ComPathMover()+0x109>
 80c4cde:      	movzx	eax, byte ptr [ebx + 0x4ce]
 80c4ce5:      	cmp	al, byte ptr [ebx + 0x4cc]
 80c4ceb:      	jne	0x80c4bfc <XMOB::ComPathMover()+0x9c>
 80c4cf1:      	mov	byte ptr [ebx + 0x4c8], 0x0
 80c4cf8:      	jmp	0x80c4c09 <XMOB::ComPathMover()+0xa9>
 80c4cfd:      	lea	esi, [esi]
 80c4d00:      	movzx	eax, byte ptr [ebx + 0x4cd]
 80c4d07:      	cmp	al, byte ptr [ebx + 0x4cb]
 80c4d0d:      	jne	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4d0f:      	movzx	eax, byte ptr [ebx + 0x4ce]
 80c4d16:      	cmp	al, byte ptr [ebx + 0x4cc]
 80c4d1c:      	jne	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4d1e:      	mov	byte ptr [ebx + 0x4d5], 0x0
 80c4d25:      	mov	byte ptr [ebx + 0x4d6], 0x0
 80c4d2c:      	mov	byte ptr [ebx + 0x4d3], 0x0
 80c4d33:      	mov	eax, dword ptr [0x91005f4]
 80c4d38:      	mov	byte ptr [ebx + 0x4c8], 0x0
 80c4d3f:      	mov	byte ptr [ebx + 0x4c9], 0x0
 80c4d46:      	mov	dword ptr [ebx + 0x4dc], eax
 80c4d4c:      	jmp	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4d51:      	cmp	byte ptr [ebx + 0x4cc], dl
 80c4d57:      	jne	0x80c4c94 <XMOB::ComPathMover()+0x134>
 80c4d5d:      	jmp	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4d62:      	mov	byte ptr [ebx + 0x4cd], al
 80c4d68:      	movzx	eax, byte ptr [ebx + 0x50]
 80c4d6c:      	mov	ecx, edi
 80c4d6e:      	mov	byte ptr [ebx + 0x4ce], dl
 80c4d74:      	mov	edx, esi
 80c4d76:      	mov	byte ptr [ebx + 0x4d3], 0x0
 80c4d7d:      	mov	byte ptr [ebx + 0x4c8], 0x1
 80c4d84:      	mov	byte ptr [ebx + 0x4d4], al
 80c4d8a:      	mov	eax, dword ptr [0x91005f4]
 80c4d8f:      	mov	byte ptr [ebx + 0x4c9], 0x0
 80c4d96:      	mov	dword ptr [ebx + 0x4e0], eax
 80c4d9c:      	mov	dword ptr [esp + 0x20], eax
 80c4da0:      	movzx	eax, dl
 80c4da3:      	mov	dword ptr [esp + 0x1c], eax
 80c4da7:      	movzx	eax, cl
 80c4daa:      	mov	dword ptr [esp + 0x18], eax
 80c4dae:      	movzx	eax, byte ptr [ebx + 0x4cc]
 80c4db5:      	mov	dword ptr [esp + 0x14], eax
 80c4db9:      	movzx	eax, byte ptr [ebx + 0x4cb]
 80c4dc0:      	mov	dword ptr [esp + 0x10], eax
 80c4dc4:      	movzx	eax, byte ptr [ebx + 0x4d4]
 80c4dcb:      	mov	dword ptr [esp + 0xc], eax
 80c4dcf:      	movzx	eax, word ptr [ebx]
 80c4dd2:      	mov	dword ptr [esp + 0x4], 0x4
 80c4dda:      	mov	dword ptr [esp], 0x8252a20
 80c4de1:      	mov	dword ptr [esp + 0x8], eax
 80c4de5:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c4dea:      	mov	dword ptr [esp + 0x18], 0x2
 80c4df2:      	mov	dword ptr [esp + 0x14], 0x2
 80c4dfa:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c4e02:      	movzx	eax, byte ptr [ebx + 0x4d8]
 80c4e09:      	mov	dword ptr [esp + 0xc], eax
 80c4e0d:      	movzx	eax, byte ptr [ebx + 0x4d7]
 80c4e14:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c4e1c:      	mov	dword ptr [esp + 0x8], eax
 80c4e20:      	mov	eax, dword ptr [ebx + 0x4c4]
 80c4e26:      	mov	dword ptr [esp], eax
 80c4e29:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c4e2e:      	jmp	0x80c4cb4 <XMOB::ComPathMover()+0x154>
 80c4e33:      	nop
 80c4e34:      	lea	esi, [esi]
 80c4e3a:      	lea	edi, [edi]

