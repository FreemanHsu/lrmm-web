server_pet_handler 0x80e0f70..0x80e1037
 80e0f70:      	push	ebp
 80e0f71:      	mov	ebp, esp
 80e0f73:      	push	ebx
 80e0f74:      	sub	esp, 0x24
 80e0f77:      	movzx	ebx, word ptr [ebp + 0x8]
 80e0f7b:      	lea	eax, [ebp - 0x7]
 80e0f7e:      	mov	dword ptr [esp + 0x4], eax
 80e0f82:      	mov	eax, dword ptr [ebp + 0xc]
 80e0f85:      	mov	dword ptr [esp + 0x8], 0x3
 80e0f8d:      	mov	dword ptr [esp], eax
 80e0f90:      	call	0x80cd310 <XPACKET::ExtractStruct(void*, unsigned short)>
 80e0f95:      	movzx	edx, byte ptr [ebp - 0x7]
 80e0f99:      	cmp	dl, 0x2
 80e0f9c:      	ja	0x80e0ff8 <HZC_RequestMoveHench(unsigned short, XPACKET*)+0x88>
 80e0f9e:      	movzx	eax, bx
 80e0fa1:      	imul	ebx, eax, 0x1da90
 80e0fa7:      	movzx	eax, dl
 80e0faa:      	imul	eax, eax, 0x554
 80e0fb0:      	mov	ecx, ebx
 80e0fb2:      	add	ecx, dword ptr [0x91005dc]
 80e0fb8:      	add	eax, ecx
 80e0fba:      	cmp	byte ptr [eax + 0x284], 0x0
 80e0fc1:      	je	0x80e0ff8 <HZC_RequestMoveHench(unsigned short, XPACKET*)+0x88>
 80e0fc3:      	cmp	byte ptr [eax + 0x2ae], 0x0
 80e0fca:      	jne	0x80e0ff8 <HZC_RequestMoveHench(unsigned short, XPACKET*)+0x88>
 80e0fcc:      	mov	byte ptr [eax + 0x76b], 0x0
 80e0fd3:      	movzx	eax, byte ptr [ebp - 0x7]
 80e0fd7:      	mov	dword ptr [esp + 0x4], 0x4
 80e0fdf:      	imul	eax, eax, 0x554
 80e0fe5:      	lea	eax, [eax + ecx + 0x284]
 80e0fec:      	mov	dword ptr [esp], eax
 80e0fef:      	call	0x8093fa0 <XHENCH_INFO::IsEffect(int)>
 80e0ff4:      	test	al, al
 80e0ff6:      	je	0x80e0ffe <HZC_RequestMoveHench(unsigned short, XPACKET*)+0x8e>
 80e0ff8:      	add	esp, 0x24
 80e0ffb:      	pop	ebx
 80e0ffc:      	pop	ebp
 80e0ffd:      	ret
 80e0ffe:      	movzx	eax, byte ptr [ebp - 0x5]
 80e1002:      	add	ebx, dword ptr [0x91005dc]
 80e1008:      	mov	dword ptr [esp + 0xc], 0x0
 80e1010:      	mov	dword ptr [esp + 0x8], eax
 80e1014:      	movzx	eax, byte ptr [ebp - 0x6]
 80e1018:      	mov	dword ptr [esp + 0x4], eax
 80e101c:      	movzx	eax, byte ptr [ebp - 0x7]
 80e1020:      	imul	eax, eax, 0x554
 80e1026:      	lea	eax, [eax + ebx + 0x280]
 80e102d:      	mov	dword ptr [esp], eax
 80e1030:      	call	0x8092d90 <XBATTLE_HENCH::Move(unsigned char, unsigned char, bool)>
 80e1035:      	jmp	0x80e0ff8 <HZC_RequestMoveHench(unsigned short, XPACKET*)+0x88>

server_owner_handler 0x80e1040..0x80e10c7
 80e1040:      	push	ebp
 80e1041:      	mov	ebp, esp
 80e1043:      	push	ebx
 80e1044:      	sub	esp, 0x24
 80e1047:      	movzx	ebx, word ptr [ebp + 0x8]
 80e104b:      	lea	eax, [ebp - 0x6]
 80e104e:      	mov	dword ptr [esp + 0x8], 0x2
 80e1056:      	mov	dword ptr [esp + 0x4], eax
 80e105a:      	mov	eax, dword ptr [ebp + 0xc]
 80e105d:      	imul	ebx, ebx, 0x1da90
 80e1063:      	mov	dword ptr [esp], eax
 80e1066:      	call	0x80cd310 <XPACKET::ExtractStruct(void*, unsigned short)>
 80e106b:      	mov	eax, ebx
 80e106d:      	add	eax, dword ptr [0x91005dc]
 80e1073:      	cmp	byte ptr [eax + 0x1af43], 0x0
 80e107a:      	je	0x80e1082 <HZC_RequestMoveHero(unsigned short, XPACKET*)+0x42>
 80e107c:      	add	esp, 0x24
 80e107f:      	pop	ebx
 80e1080:      	pop	ebp
 80e1081:      	ret
 80e1082:      	mov	byte ptr [eax + 0x1d7ef], 0x0
 80e1089:      	add	eax, 0x6c
 80e108c:      	mov	dword ptr [esp + 0x4], 0x4
 80e1094:      	mov	dword ptr [esp], eax
 80e1097:      	call	0x809b4f0 <XHERO::IsEffect(int)>
 80e109c:      	test	al, al
 80e109e:      	jne	0x80e107c <HZC_RequestMoveHero(unsigned short, XPACKET*)+0x3c>
 80e10a0:      	movzx	eax, byte ptr [ebp - 0x5]
 80e10a4:      	add	ebx, dword ptr [0x91005dc]
 80e10aa:      	mov	dword ptr [esp + 0x8], eax
 80e10ae:      	movzx	eax, byte ptr [ebp - 0x6]
 80e10b2:      	mov	dword ptr [esp + 0x4], eax
 80e10b6:      	lea	eax, [ebx + 0x6c]
 80e10b9:      	mov	dword ptr [esp], eax
 80e10bc:      	call	0x80a1f60 <XHERO::Move(unsigned char, unsigned char)>
 80e10c1:      	add	esp, 0x24
 80e10c4:      	pop	ebx
 80e10c5:      	pop	ebp
 80e10c6:      	ret

server_pet_move 0x8092d90..0x8092f7e
 8092d90:      	push	ebp
 8092d91:      	mov	ebp, esp
 8092d93:      	sub	esp, 0x48
 8092d96:      	mov	dword ptr [ebp - 0xc], ebx
 8092d99:      	mov	ebx, dword ptr [ebp + 0x8]
 8092d9c:      	mov	dword ptr [ebp - 0x8], esi
 8092d9f:      	movzx	esi, byte ptr [ebp + 0xc]
 8092da3:      	mov	dword ptr [ebp - 0x4], edi
 8092da6:      	movzx	edx, byte ptr [ebp + 0x14]
 8092daa:      	movzx	edi, byte ptr [ebp + 0x10]
 8092dae:      	mov	eax, esi
 8092db0:      	cmp	byte ptr [ebx + 0x4b1], al
 8092db6:      	je	0x8092df1 <XBATTLE_HENCH::Move(unsigned char, unsigned char, bool)+0x61>
 8092db8:      	cmp	byte ptr [ebx + 0x4b8], 0x0
 8092dbf:      	je	0x8092e06 <XBATTLE_HENCH::Move(unsigned char, unsigned char, bool)+0x76>
 8092dc1:      	cmp	dl, 0x1
 8092dc4:      	mov	edx, edi
 8092dc6:      	sbb	eax, eax
 8092dc8:      	add	eax, 0x2
 8092dcb:      	mov	byte ptr [ebx + 0x4b9], al
 8092dd1:      	mov	eax, esi
 8092dd3:      	mov	byte ptr [ebx + 0x4bc], al
 8092dd9:      	mov	eax, 0x1
 8092dde:      	mov	byte ptr [ebx + 0x4bd], dl
 8092de4:      	mov	ebx, dword ptr [ebp - 0xc]
 8092de7:      	mov	esi, dword ptr [ebp - 0x8]
 8092dea:      	mov	edi, dword ptr [ebp - 0x4]
 8092ded:      	mov	esp, ebp
 8092def:      	pop	ebp
 8092df0:      	ret
 8092df1:      	xor	eax, eax
 8092df3:      	mov	ecx, edi
 8092df5:      	cmp	byte ptr [ebx + 0x4b2], cl
 8092dfb:      	je	0x8092de4 <XBATTLE_HENCH::Move(unsigned char, unsigned char, bool)+0x54>
 8092dfd:      	cmp	byte ptr [ebx + 0x4b8], 0x0
 8092e04:      	jne	0x8092dc1 <XBATTLE_HENCH::Move(unsigned char, unsigned char, bool)+0x31>
 8092e06:      	mov	ecx, esi
 8092e08:      	mov	eax, edi
 8092e0a:      	mov	byte ptr [ebx + 0x4bb], al
 8092e10:      	mov	eax, dword ptr [ebx + 0x4b4]
 8092e16:      	mov	byte ptr [ebx + 0x4b9], 0x0
 8092e1d:      	mov	byte ptr [ebx + 0x4ba], cl
 8092e23:      	mov	byte ptr [ebx + 0x4c0], 0x0
 8092e2a:      	mov	ecx, dword ptr [0x91005f4]
 8092e30:      	mov	byte ptr [ebx + 0x4b8], 0x1
 8092e37:      	mov	dword ptr [ebx + 0x4c8], ecx
 8092e3d:      	movzx	edx, byte ptr [eax + 0x1af45]
 8092e44:      	movzx	eax, byte ptr [ebx + 0x11]
 8092e48:      	mov	byte ptr [ebx + 0x4c1], dl
 8092e4e:      	shl	eax, 0x5
 8092e51:      	or	edx, eax
 8092e53:      	mov	byte ptr [ebp - 0x15], dl
 8092e56:      	movzx	eax, byte ptr [ebx + 0x4b1]
 8092e5d:      	mov	edx, esi
 8092e5f:      	mov	byte ptr [ebp - 0x14], al
 8092e62:      	movzx	eax, byte ptr [ebx + 0x4b2]
 8092e69:      	mov	byte ptr [ebp - 0x12], dl
 8092e6c:      	mov	dword ptr [ebp - 0x10], ecx
 8092e6f:      	mov	dword ptr [esp], 0x824e980
 8092e76:      	mov	byte ptr [ebp - 0x13], al
 8092e79:      	mov	eax, edi
 8092e7b:      	mov	byte ptr [ebp - 0x11], al
 8092e7e:      	call	0x80cc790 <XPACKET::Clean()>
 8092e83:      	mov	dword ptr [esp + 0x4], 0x76
 8092e8b:      	mov	dword ptr [esp], 0x824e980
 8092e92:      	call	0x80cc7d0 <XPACKET::AddByte(unsigned char)>
 8092e97:      	lea	eax, [ebp - 0x15]
 8092e9a:      	mov	dword ptr [esp + 0x4], eax
 8092e9e:      	mov	dword ptr [esp + 0x8], 0x9
 8092ea6:      	mov	dword ptr [esp], 0x824e980
 8092ead:      	call	0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>
 8092eb2:      	mov	dword ptr [esp + 0x4], 0x824e980
 8092eba:      	mov	eax, dword ptr [ebx + 0x4b4]
 8092ec0:      	movzx	eax, word ptr [eax + 0x2]
 8092ec4:      	mov	dword ptr [esp], eax
 8092ec7:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 8092ecc:      	mov	eax, dword ptr [0x91005f4]
 8092ed1:      	mov	edx, edi
 8092ed3:      	mov	ecx, esi
 8092ed5:      	mov	dword ptr [esp + 0x20], eax
 8092ed9:      	movzx	eax, dl
 8092edc:      	mov	dword ptr [esp + 0x1c], eax
 8092ee0:      	movzx	eax, cl
 8092ee3:      	mov	dword ptr [esp + 0x18], eax
 8092ee7:      	movzx	eax, byte ptr [ebx + 0x4b2]
 8092eee:      	mov	dword ptr [esp + 0x14], eax
 8092ef2:      	movzx	eax, byte ptr [ebx + 0x4b1]
 8092ef9:      	mov	dword ptr [esp + 0x10], eax
 8092efd:      	movzx	eax, byte ptr [ebx + 0x4c1]
 8092f04:      	mov	dword ptr [esp + 0xc], eax
 8092f08:      	mov	eax, dword ptr [ebx + 0x4b4]
 8092f0e:      	movzx	eax, word ptr [eax + 0x2]
 8092f12:      	mov	dword ptr [esp + 0x8], eax
 8092f16:      	movzx	eax, byte ptr [ebx + 0x11]
 8092f1a:      	mov	dword ptr [esp], 0x824e980
 8092f21:      	mov	dword ptr [esp + 0x4], eax
 8092f25:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 8092f2a:      	mov	edx, dword ptr [ebx + 0x4b4]
 8092f30:      	mov	dword ptr [esp + 0x18], 0x2
 8092f38:      	mov	dword ptr [esp + 0x14], 0x2
 8092f40:      	movzx	eax, word ptr [edx + 0x2]
 8092f44:      	mov	dword ptr [esp + 0x10], eax
 8092f48:      	movzx	eax, byte ptr [ebx + 0x4c5]
 8092f4f:      	mov	dword ptr [esp + 0xc], eax
 8092f53:      	movzx	eax, byte ptr [ebx + 0x4c4]
 8092f5a:      	mov	dword ptr [esp + 0x4], 0x824e980
 8092f62:      	mov	dword ptr [esp + 0x8], eax
 8092f66:      	mov	eax, dword ptr [edx + 0x1da6c]
 8092f6c:      	mov	dword ptr [esp], eax
 8092f6f:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 8092f74:      	mov	eax, 0x1
 8092f79:      	jmp	0x8092de4 <XBATTLE_HENCH::Move(unsigned char, unsigned char, bool)+0x54>

server_owner_move 0x80a1f60..0x80a2112
 80a1f60:      	push	ebp
 80a1f61:      	mov	ebp, esp
 80a1f63:      	sub	esp, 0x48
 80a1f66:      	mov	dword ptr [ebp - 0xc], ebx
 80a1f69:      	mov	ebx, dword ptr [ebp + 0x8]
 80a1f6c:      	mov	dword ptr [ebp - 0x8], esi
 80a1f6f:      	movzx	esi, byte ptr [ebp + 0xc]
 80a1f73:      	mov	dword ptr [ebp - 0x4], edi
 80a1f76:      	movzx	edi, byte ptr [ebp + 0x10]
 80a1f7a:      	mov	eax, esi
 80a1f7c:      	cmp	byte ptr [ebx + 0x1e], al
 80a1f7f:      	je	0x80a1fb3 <XHERO::Move(unsigned char, unsigned char)+0x53>
 80a1f81:      	cmp	byte ptr [ebx + 0x1aed4], 0x0
 80a1f88:      	je	0x80a1fc5 <XHERO::Move(unsigned char, unsigned char)+0x65>
 80a1f8a:      	mov	eax, esi
 80a1f8c:      	mov	edx, edi
 80a1f8e:      	mov	byte ptr [ebx + 0x1aedc], al
 80a1f94:      	mov	eax, 0x1
 80a1f99:      	mov	byte ptr [ebx + 0x1aed5], 0x1
 80a1fa0:      	mov	byte ptr [ebx + 0x1aedd], dl
 80a1fa6:      	mov	ebx, dword ptr [ebp - 0xc]
 80a1fa9:      	mov	esi, dword ptr [ebp - 0x8]
 80a1fac:      	mov	edi, dword ptr [ebp - 0x4]
 80a1faf:      	mov	esp, ebp
 80a1fb1:      	pop	ebp
 80a1fb2:      	ret
 80a1fb3:      	xor	eax, eax
 80a1fb5:      	mov	edx, edi
 80a1fb7:      	cmp	byte ptr [ebx + 0x1f], dl
 80a1fba:      	je	0x80a1fa6 <XHERO::Move(unsigned char, unsigned char)+0x46>
 80a1fbc:      	cmp	byte ptr [ebx + 0x1aed4], 0x0
 80a1fc3:      	jne	0x80a1f8a <XHERO::Move(unsigned char, unsigned char)+0x2a>
 80a1fc5:      	mov	eax, esi
 80a1fc7:      	mov	edx, edi
 80a1fc9:      	mov	byte ptr [ebx + 0x1aeda], al
 80a1fcf:      	movzx	eax, byte ptr [ebx + 0x1e]
 80a1fd3:      	mov	byte ptr [ebx + 0x1aedb], dl
 80a1fd9:      	mov	byte ptr [ebx + 0x1aee0], 0x0
 80a1fe0:      	mov	edx, dword ptr [0x91005f4]
 80a1fe6:      	mov	byte ptr [ebx + 0x1aed4], 0x1
 80a1fed:      	mov	byte ptr [ebx + 0x1aed5], 0x0
 80a1ff4:      	mov	dword ptr [ebx + 0x1aee8], edx
 80a1ffa:      	mov	byte ptr [ebp - 0x14], al
 80a1ffd:      	movzx	eax, byte ptr [ebx + 0x1f]
 80a2001:      	mov	dword ptr [ebp - 0x10], edx
 80a2004:      	mov	dword ptr [esp], 0x82509c0
 80a200b:      	mov	byte ptr [ebp - 0x13], al
 80a200e:      	mov	eax, esi
 80a2010:      	mov	byte ptr [ebp - 0x12], al
 80a2013:      	mov	eax, edi
 80a2015:      	mov	byte ptr [ebp - 0x11], al
 80a2018:      	call	0x80cc790 <XPACKET::Clean()>
 80a201d:      	mov	dword ptr [esp + 0x4], 0x75
 80a2025:      	mov	dword ptr [esp], 0x82509c0
 80a202c:      	call	0x80cc7d0 <XPACKET::AddByte(unsigned char)>
 80a2031:      	lea	eax, [ebp - 0x14]
 80a2034:      	mov	dword ptr [esp + 0x4], eax
 80a2038:      	mov	dword ptr [esp + 0x8], 0x8
 80a2040:      	mov	dword ptr [esp], 0x82509c0
 80a2047:      	call	0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>
 80a204c:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80a2054:      	mov	eax, dword ptr [ebx + 0x1aed0]
 80a205a:      	movzx	eax, word ptr [eax + 0x2]
 80a205e:      	mov	dword ptr [esp], eax
 80a2061:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 80a2066:      	mov	eax, dword ptr [0x91005f4]
 80a206b:      	mov	edx, edi
 80a206d:      	mov	dword ptr [esp + 0x20], eax
 80a2071:      	movzx	eax, dl
 80a2074:      	mov	edx, esi
 80a2076:      	mov	dword ptr [esp + 0x1c], eax
 80a207a:      	movzx	eax, dl
 80a207d:      	mov	dword ptr [esp + 0x18], eax
 80a2081:      	movzx	eax, byte ptr [ebx + 0x1f]
 80a2085:      	mov	dword ptr [esp + 0x14], eax
 80a2089:      	movzx	eax, byte ptr [ebx + 0x1e]
 80a208d:      	mov	dword ptr [esp + 0x10], eax
 80a2091:      	movzx	eax, byte ptr [ebx + 0x1aed9]
 80a2098:      	mov	dword ptr [esp + 0xc], eax
 80a209c:      	mov	eax, dword ptr [ebx + 0x1aed0]
 80a20a2:      	movzx	eax, word ptr [eax + 0x2]
 80a20a6:      	mov	dword ptr [esp + 0x4], 0x3
 80a20ae:      	mov	dword ptr [esp], 0x82509c0
 80a20b5:      	mov	dword ptr [esp + 0x8], eax
 80a20b9:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80a20be:      	mov	edx, dword ptr [ebx + 0x1aed0]
 80a20c4:      	mov	dword ptr [esp + 0x18], 0x2
 80a20cc:      	mov	dword ptr [esp + 0x14], 0x2
 80a20d4:      	movzx	eax, word ptr [edx + 0x2]
 80a20d8:      	mov	dword ptr [esp + 0x10], eax
 80a20dc:      	movzx	eax, byte ptr [ebx + 0x1aee4]
 80a20e3:      	mov	dword ptr [esp + 0xc], eax
 80a20e7:      	movzx	eax, byte ptr [ebx + 0x1aee3]
 80a20ee:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80a20f6:      	mov	dword ptr [esp + 0x8], eax
 80a20fa:      	mov	eax, dword ptr [edx + 0x1da6c]
 80a2100:      	mov	dword ptr [esp], eax
 80a2103:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80a2108:      	mov	eax, 0x1
 80a210d:      	jmp	0x80a1fa6 <XHERO::Move(unsigned char, unsigned char)+0x46>

server_move_dispatch 0x812cea4..0x812ceb0

