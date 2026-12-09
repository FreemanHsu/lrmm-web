080c2ca0 <XMOB::Stop()>:
 80c2ca0:      	push	ebp
 80c2ca1:      	mov	ebp, esp
 80c2ca3:      	push	ebx
 80c2ca4:      	sub	esp, 0x24
 80c2ca7:      	mov	ebx, dword ptr [ebp + 0x8]
 80c2caa:      	movzx	eax, byte ptr [ebx + 0x4cd]
 80c2cb1:      	cmp	al, byte ptr [ebx + 0x4cb]
 80c2cb7:      	je	0x80c2d88 <XMOB::Stop()+0xe8>
 80c2cbd:      	movzx	edx, byte ptr [ebx + 0x4cc]
 80c2cc4:      	movzx	ecx, byte ptr [ebx + 0x4cb]
 80c2ccb:      	mov	eax, dword ptr [0x91005f4]
 80c2cd0:      	mov	dword ptr [ebx + 0x4e0], eax
 80c2cd6:      	mov	dword ptr [esp + 0x20], eax
 80c2cda:      	mov	dword ptr [esp + 0x1c], edx
 80c2cde:      	mov	dword ptr [esp + 0x18], ecx
 80c2ce2:      	mov	dword ptr [esp + 0x14], edx
 80c2ce6:      	mov	dword ptr [esp + 0x10], ecx
 80c2cea:      	movzx	eax, byte ptr [ebx + 0x4d4]
 80c2cf1:      	mov	dword ptr [esp + 0xc], eax
 80c2cf5:      	movzx	eax, word ptr [ebx]
 80c2cf8:      	mov	dword ptr [esp + 0x4], 0x4
 80c2d00:      	mov	dword ptr [esp], 0x8252a20
 80c2d07:      	mov	dword ptr [esp + 0x8], eax
 80c2d0b:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c2d10:      	mov	dword ptr [esp + 0x18], 0x2
 80c2d18:      	mov	dword ptr [esp + 0x14], 0x2
 80c2d20:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c2d28:      	movzx	eax, byte ptr [ebx + 0x4d8]
 80c2d2f:      	mov	dword ptr [esp + 0xc], eax
 80c2d33:      	movzx	eax, byte ptr [ebx + 0x4d7]
 80c2d3a:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c2d42:      	mov	dword ptr [esp + 0x8], eax
 80c2d46:      	mov	eax, dword ptr [ebx + 0x4c4]
 80c2d4c:      	mov	dword ptr [esp], eax
 80c2d4f:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c2d54:      	mov	byte ptr [ebx + 0x4d5], 0x0
 80c2d5b:      	mov	byte ptr [ebx + 0x4d6], 0x0
 80c2d62:      	mov	byte ptr [ebx + 0x4d3], 0x0
 80c2d69:      	mov	eax, dword ptr [0x91005f4]
 80c2d6e:      	mov	byte ptr [ebx + 0x4c8], 0x0
 80c2d75:      	mov	byte ptr [ebx + 0x4c9], 0x0
 80c2d7c:      	mov	dword ptr [ebx + 0x4dc], eax
 80c2d82:      	add	esp, 0x24
 80c2d85:      	pop	ebx
 80c2d86:      	pop	ebp
 80c2d87:      	ret
 80c2d88:      	movzx	eax, byte ptr [ebx + 0x4ce]
 80c2d8f:      	cmp	al, byte ptr [ebx + 0x4cc]
 80c2d95:      	jne	0x80c2cbd <XMOB::Stop()+0x1d>
 80c2d9b:      	jmp	0x80c2d54 <XMOB::Stop()+0xb4>
 80c2d9d:      	nop
 80c2d9e:      	nop

