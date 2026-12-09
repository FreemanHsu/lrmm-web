080c4e40 <XMOB::ComPathFinder()>:
 80c4e40:      	push	ebp
 80c4e41:      	mov	ebp, esp
 80c4e43:      	push	edi
 80c4e44:      	push	esi
 80c4e45:      	push	ebx
 80c4e46:      	sub	esp, 0x8c
 80c4e4c:      	mov	eax, dword ptr [ebp + 0x8]
 80c4e4f:      	cmp	byte ptr [eax + 0x4c8], 0x0
 80c4e56:      	je	0x80c5104 <XMOB::ComPathFinder()+0x2c4>
 80c4e5c:      	cmp	byte ptr [eax + 0x4d6], 0x0
 80c4e63:      	jne	0x80c5104 <XMOB::ComPathFinder()+0x2c4>
 80c4e69:      	movzx	ecx, byte ptr [eax + 0x4cd]
 80c4e70:      	movzx	edx, byte ptr [eax + 0x4cb]
 80c4e77:      	cmp	cl, dl
 80c4e79:      	jne	0x80c4e90 <XMOB::ComPathFinder()+0x50>
 80c4e7b:      	mov	ebx, eax
 80c4e7d:      	movzx	eax, byte ptr [eax + 0x4ce]
 80c4e84:      	cmp	al, byte ptr [ebx + 0x4cc]
 80c4e8a:      	je	0x80c5219 <XMOB::ComPathFinder()+0x3d9>
 80c4e90:      	mov	eax, dword ptr [ebp + 0x8]
 80c4e93:      	movzx	ecx, cl
 80c4e96:      	movzx	edi, dl
 80c4e99:      	mov	dword ptr [ebp - 0x70], ecx
 80c4e9c:      	movzx	esi, byte ptr [eax + 0x4ce]
 80c4ea3:      	movzx	ebx, byte ptr [eax + 0x4cc]
 80c4eaa:      	mov	dword ptr [esp + 0x8], ecx
 80c4eae:      	mov	dword ptr [esp], edi
 80c4eb1:      	mov	dword ptr [esp + 0xc], esi
 80c4eb5:      	mov	dword ptr [esp + 0x4], ebx
 80c4eb9:      	call	0x8090ee0 <xGetTileDistance(int, int, int, int)>
 80c4ebe:      	movzx	eax, ax
 80c4ec1:      	mov	dword ptr [ebp - 0x6c], eax
 80c4ec4:      	sub	eax, 0x1
 80c4ec7:      	jle	0x80c4ee9 <XMOB::ComPathFinder()+0xa9>
 80c4ec9:      	mov	edx, esi
 80c4ecb:      	sub	edx, ebx
 80c4ecd:      	mov	eax, edx
 80c4ecf:      	sar	eax, 0x1f
 80c4ed2:      	xor	edx, eax
 80c4ed4:      	sub	edx, eax
 80c4ed6:      	mov	eax, dword ptr [ebp - 0x70]
 80c4ed9:      	sub	eax, edi
 80c4edb:      	mov	ecx, eax
 80c4edd:      	sar	ecx, 0x1f
 80c4ee0:      	xor	eax, ecx
 80c4ee2:      	sub	eax, ecx
 80c4ee4:      	add	edx, eax
 80c4ee6:      	add	dword ptr [ebp - 0x6c], edx
 80c4ee9:      	mov	dword ptr [ebp - 0x60], 0x0
 80c4ef0:      	jmp	0x80c4f23 <XMOB::ComPathFinder()+0xe3>
 80c4ef2:      	mov	edx, dword ptr [ebp - 0x68]
 80c4ef5:      	sub	edx, ebx
 80c4ef7:      	mov	eax, edx
 80c4ef9:      	sar	eax, 0x1f
 80c4efc:      	xor	edx, eax
 80c4efe:      	sub	edx, eax
 80c4f00:      	mov	eax, dword ptr [ebp - 0x64]
 80c4f03:      	sub	eax, esi
 80c4f05:      	mov	ecx, eax
 80c4f07:      	sar	ecx, 0x1f
 80c4f0a:      	xor	eax, ecx
 80c4f0c:      	sub	eax, ecx
 80c4f0e:      	mov	ecx, dword ptr [ebp - 0x60]
 80c4f11:      	add	edx, eax
 80c4f13:      	add	dword ptr [ebp - 0x60], 0x1
 80c4f17:      	add	edx, edi
 80c4f19:      	cmp	dword ptr [ebp - 0x60], 0x8
 80c4f1d:      	mov	dword ptr [ebp + 8*ecx - 0x50], edx
 80c4f21:      	je	0x80c4fa2 <XMOB::ComPathFinder()+0x162>
 80c4f23:      	lea	edx, [ebp - 0x14]
 80c4f26:      	lea	ecx, [ebp - 0x10]
 80c4f29:      	mov	dword ptr [esp + 0x8], edx
 80c4f2d:      	mov	dword ptr [esp + 0x4], ecx
 80c4f31:      	mov	ebx, dword ptr [ebp - 0x60]
 80c4f34:      	mov	dword ptr [esp], ebx
 80c4f37:      	call	0x8091020 <xReturnXYAtDirection(int, int*, int*)>
 80c4f3c:      	mov	eax, dword ptr [ebp + 0x8]
 80c4f3f:      	movzx	edx, byte ptr [eax + 0x4cd]
 80c4f46:      	movzx	esi, byte ptr [eax + 0x4cb]
 80c4f4d:      	movzx	ebx, byte ptr [eax + 0x4cc]
 80c4f54:      	add	esi, dword ptr [ebp - 0x10]
 80c4f57:      	mov	dword ptr [ebp - 0x64], edx
 80c4f5a:      	movzx	ecx, byte ptr [eax + 0x4ce]
 80c4f61:      	add	ebx, dword ptr [ebp - 0x14]
 80c4f64:      	mov	dword ptr [ebp - 0x10], esi
 80c4f67:      	mov	dword ptr [ebp - 0x14], ebx
 80c4f6a:      	mov	dword ptr [ebp - 0x68], ecx
 80c4f6d:      	mov	dword ptr [esp + 0xc], ecx
 80c4f71:      	mov	dword ptr [esp + 0x8], edx
 80c4f75:      	mov	dword ptr [esp + 0x4], ebx
 80c4f79:      	mov	dword ptr [esp], esi
 80c4f7c:      	call	0x8090ee0 <xGetTileDistance(int, int, int, int)>
 80c4f81:      	movzx	edi, ax
 80c4f84:      	mov	eax, dword ptr [ebp - 0x60]
 80c4f87:      	cmp	edi, 0x1
 80c4f8a:      	mov	dword ptr [ebp + 8*eax - 0x54], eax
 80c4f8e:      	jg	0x80c4ef2 <XMOB::ComPathFinder()+0xb2>
 80c4f94:      	add	dword ptr [ebp - 0x60], 0x1
 80c4f98:      	cmp	dword ptr [ebp - 0x60], 0x8
 80c4f9c:      	mov	dword ptr [ebp + 8*eax - 0x50], edi
 80c4fa0:      	jne	0x80c4f23 <XMOB::ComPathFinder()+0xe3>
 80c4fa2:      	lea	eax, [ebp - 0x54]
 80c4fa5:      	xor	ebx, ebx
 80c4fa7:      	mov	dword ptr [esp], eax
 80c4faa:      	mov	dword ptr [esp + 0x8], 0x7
 80c4fb2:      	mov	dword ptr [esp + 0x4], 0x0
 80c4fba:      	call	0x8090f40 <xSortData(XSORTDATA*, int, int)>
 80c4fbf:      	mov	eax, dword ptr [ebp - 0x54]
 80c4fc2:      	mov	edx, dword ptr [ebp + 0x8]
 80c4fc5:      	mov	byte ptr [edx + 0x4ca], al
 80c4fcb:      	jmp	0x80c5042 <XMOB::ComPathFinder()+0x202>
 80c4fcd:      	lea	esi, [esi]
 80c4fd0:      	lea	edx, [ebp - 0x10]
 80c4fd3:      	lea	eax, [ebp - 0x14]
 80c4fd6:      	mov	dword ptr [esp + 0x4], edx
 80c4fda:      	mov	dword ptr [esp + 0x8], eax
 80c4fde:      	mov	eax, dword ptr [ebp + 8*ebx - 0x54]
 80c4fe2:      	mov	dword ptr [esp], eax
 80c4fe5:      	call	0x8091020 <xReturnXYAtDirection(int, int*, int*)>
 80c4fea:      	mov	ecx, dword ptr [ebp + 0x8]
 80c4fed:      	movzx	edx, byte ptr [ecx + 0x4cb]
 80c4ff4:      	movzx	eax, byte ptr [ecx + 0x4cc]
 80c4ffb:      	add	eax, dword ptr [ebp - 0x14]
 80c4ffe:      	add	edx, dword ptr [ebp - 0x10]
 80c5001:      	mov	dword ptr [ebp - 0x14], eax
 80c5004:      	mov	dword ptr [ebp - 0x10], edx
 80c5007:      	mov	dword ptr [esp + 0xc], 0x2
 80c500f:      	mov	dword ptr [esp + 0x8], eax
 80c5013:      	mov	dword ptr [esp + 0x4], edx
 80c5017:      	mov	eax, dword ptr [ecx + 0x4c4]
 80c501d:      	mov	dword ptr [esp], eax
 80c5020:      	call	0x80bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>
 80c5025:      	test	al, al
 80c5027:      	jne	0x80c5036 <XMOB::ComPathFinder()+0x1f6>
 80c5029:      	mov	eax, dword ptr [ebp - 0x6c]
 80c502c:      	cmp	eax, dword ptr [ebp + 8*ebx - 0x50]
 80c5030:      	jg	0x80c50c7 <XMOB::ComPathFinder()+0x287>
 80c5036:      	add	ebx, 0x1
 80c5039:      	cmp	ebx, 0x7
 80c503c:      	jg	0x80c5110 <XMOB::ComPathFinder()+0x2d0>
 80c5042:      	cmp	ebx, 0x6
 80c5045:      	jg	0x80c4fd0 <XMOB::ComPathFinder()+0x190>
 80c5047:      	lea	esi, [ebx + 0x1]
 80c504a:      	mov	eax, dword ptr [ebp + 8*ebx - 0x50]
 80c504e:      	cmp	eax, dword ptr [ebp + 8*esi - 0x50]
 80c5052:      	jne	0x80c4fd0 <XMOB::ComPathFinder()+0x190>
 80c5058:      	test	byte ptr [ebp + 8*ebx - 0x54], 0x1
 80c505d:      	jne	0x80c4fd0 <XMOB::ComPathFinder()+0x190>
 80c5063:      	lea	ecx, [ebp - 0x14]
 80c5066:      	lea	eax, [ebp - 0x10]
 80c5069:      	mov	dword ptr [esp + 0x8], ecx
 80c506d:      	mov	dword ptr [esp + 0x4], eax
 80c5071:      	mov	eax, dword ptr [ebp + 8*esi - 0x54]
 80c5075:      	mov	dword ptr [esp], eax
 80c5078:      	call	0x8091020 <xReturnXYAtDirection(int, int*, int*)>
 80c507d:      	mov	ecx, dword ptr [ebp + 0x8]
 80c5080:      	movzx	edx, byte ptr [ecx + 0x4cb]
 80c5087:      	movzx	eax, byte ptr [ecx + 0x4cc]
 80c508e:      	add	eax, dword ptr [ebp - 0x14]
 80c5091:      	add	edx, dword ptr [ebp - 0x10]
 80c5094:      	mov	dword ptr [ebp - 0x14], eax
 80c5097:      	mov	dword ptr [ebp - 0x10], edx
 80c509a:      	mov	dword ptr [esp + 0xc], 0x2
 80c50a2:      	mov	dword ptr [esp + 0x8], eax
 80c50a6:      	mov	dword ptr [esp + 0x4], edx
 80c50aa:      	mov	eax, dword ptr [ecx + 0x4c4]
 80c50b0:      	mov	dword ptr [esp], eax
 80c50b3:      	call	0x80bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>
 80c50b8:      	test	al, al
 80c50ba:      	jne	0x80c4fd0 <XMOB::ComPathFinder()+0x190>
 80c50c0:      	mov	ebx, esi
 80c50c2:      	jmp	0x80c5039 <XMOB::ComPathFinder()+0x1f9>
 80c50c7:      	mov	edx, dword ptr [ebp + 8*ebx - 0x54]
 80c50cb:      	cmp	edx, 0x2
 80c50ce:      	nop
 80c50d0:      	je	0x80c524c <XMOB::ComPathFinder()+0x40c>
 80c50d6:      	cmp	edx, 0x6
 80c50d9:      	je	0x80c524c <XMOB::ComPathFinder()+0x40c>
 80c50df:      	mov	ebx, dword ptr [ebp + 0x8]
 80c50e2:      	mov	byte ptr [ebx + 0x4d5], 0x20
 80c50e9:      	mov	eax, dword ptr [ebp - 0x10]
 80c50ec:      	mov	ecx, dword ptr [ebp + 0x8]
 80c50ef:      	mov	byte ptr [ecx + 0x4d1], al
 80c50f5:      	mov	eax, dword ptr [ebp - 0x14]
 80c50f8:      	mov	byte ptr [ecx + 0x4ca], dl
 80c50fe:      	mov	byte ptr [ecx + 0x4d2], al
 80c5104:      	add	esp, 0x8c
 80c510a:      	pop	ebx
 80c510b:      	pop	esi
 80c510c:      	pop	edi
 80c510d:      	pop	ebp
 80c510e:      	ret
 80c510f:      	nop
 80c5110:      	mov	ebx, dword ptr [ebp + 0x8]
 80c5113:      	movzx	eax, byte ptr [ebx + 0x4cd]
 80c511a:      	cmp	al, byte ptr [ebx + 0x4cb]
 80c5120:      	je	0x80c5204 <XMOB::ComPathFinder()+0x3c4>
 80c5126:      	mov	edx, dword ptr [ebp + 0x8]
 80c5129:      	mov	eax, dword ptr [0x91005f4]
 80c512e:      	mov	ecx, edx
 80c5130:      	mov	dword ptr [edx + 0x4e0], eax
 80c5136:      	movzx	ecx, byte ptr [ecx + 0x4cb]
 80c513d:      	movzx	edx, byte ptr [edx + 0x4cc]
 80c5144:      	mov	dword ptr [esp + 0x20], eax
 80c5148:      	mov	dword ptr [esp + 0x18], ecx
 80c514c:      	mov	dword ptr [esp + 0x1c], edx
 80c5150:      	mov	dword ptr [esp + 0x14], edx
 80c5154:      	mov	dword ptr [esp + 0x10], ecx
 80c5158:      	mov	ebx, dword ptr [ebp + 0x8]
 80c515b:      	movzx	eax, byte ptr [ebx + 0x4d4]
 80c5162:      	mov	dword ptr [esp + 0xc], eax
 80c5166:      	movzx	eax, word ptr [ebx]
 80c5169:      	mov	dword ptr [esp + 0x4], 0x4
 80c5171:      	mov	dword ptr [esp], 0x8252a20
 80c5178:      	mov	dword ptr [esp + 0x8], eax
 80c517c:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c5181:      	mov	dword ptr [esp + 0x18], 0x2
 80c5189:      	mov	dword ptr [esp + 0x14], 0x2
 80c5191:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c5199:      	movzx	eax, byte ptr [ebx + 0x4d8]
 80c51a0:      	mov	dword ptr [esp + 0xc], eax
 80c51a4:      	movzx	eax, byte ptr [ebx + 0x4d7]
 80c51ab:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c51b3:      	mov	dword ptr [esp + 0x8], eax
 80c51b7:      	mov	eax, dword ptr [ebx + 0x4c4]
 80c51bd:      	mov	dword ptr [esp], eax
 80c51c0:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c51c5:      	mov	eax, dword ptr [ebp + 0x8]
 80c51c8:      	mov	byte ptr [eax + 0x4d5], 0x0
 80c51cf:      	mov	byte ptr [eax + 0x4d6], 0x0
 80c51d6:      	mov	byte ptr [eax + 0x4d3], 0x0
 80c51dd:      	mov	edx, dword ptr [ebp + 0x8]
 80c51e0:      	mov	byte ptr [eax + 0x4c8], 0x0
 80c51e7:      	mov	byte ptr [eax + 0x4c9], 0x0
 80c51ee:      	mov	eax, dword ptr [0x91005f4]
 80c51f3:      	mov	dword ptr [edx + 0x4dc], eax
 80c51f9:      	add	esp, 0x8c
 80c51ff:      	pop	ebx
 80c5200:      	pop	esi
 80c5201:      	pop	edi
 80c5202:      	pop	ebp
 80c5203:      	ret
 80c5204:      	movzx	eax, byte ptr [ebx + 0x4ce]
 80c520b:      	cmp	al, byte ptr [ebx + 0x4cc]
 80c5211:      	jne	0x80c5126 <XMOB::ComPathFinder()+0x2e6>
 80c5217:      	jmp	0x80c51c5 <XMOB::ComPathFinder()+0x385>
 80c5219:      	mov	byte ptr [ebx + 0x4d5], 0x0
 80c5220:      	mov	byte ptr [ebx + 0x4d6], 0x0
 80c5227:      	mov	byte ptr [ebx + 0x4d3], 0x0
 80c522e:      	mov	eax, dword ptr [0x91005f4]
 80c5233:      	mov	byte ptr [ebx + 0x4c8], 0x0
 80c523a:      	mov	byte ptr [ebx + 0x4c9], 0x0
 80c5241:      	mov	dword ptr [ebx + 0x4dc], eax
 80c5247:      	jmp	0x80c5104 <XMOB::ComPathFinder()+0x2c4>
 80c524c:      	mov	ecx, dword ptr [ebp + 0x8]
 80c524f:      	mov	byte ptr [ecx + 0x4d5], 0x40
 80c5256:      	jmp	0x80c50e9 <XMOB::ComPathFinder()+0x2a9>
 80c525b:      	nop
 80c525c:      	lea	esi, [esi + eiz]

