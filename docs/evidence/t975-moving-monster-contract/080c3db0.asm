080c3db0 <XMOB::ComAttack()>:
 80c3db0:      	push	ebp
 80c3db1:      	mov	ebp, esp
 80c3db3:      	push	edi
 80c3db4:      	push	esi
 80c3db5:      	push	ebx
 80c3db6:      	sub	esp, 0xac
 80c3dbc:      	mov	eax, dword ptr [ebp + 0x8]
 80c3dbf:      	cmp	byte ptr [eax + 0x4d6], 0x0
 80c3dc6:      	je	0x80c3dd0 <XMOB::ComAttack()+0x20>
 80c3dc8:      	lea	esp, [ebp - 0xc]
 80c3dcb:      	pop	ebx
 80c3dcc:      	pop	esi
 80c3dcd:      	pop	edi
 80c3dce:      	pop	ebp
 80c3dcf:      	ret
 80c3dd0:      	mov	dword ptr [esp], eax
 80c3dd3:      	call	0x80c3720 <XMOB::CheckDamageList()>
 80c3dd8:      	mov	edx, dword ptr [ebp + 0x8]
 80c3ddb:      	mov	ecx, dword ptr [ebp + 0x8]
 80c3dde:      	add	edx, 0x4fc
 80c3de4:      	cmp	dword ptr [ecx + 0x4fc], edx
 80c3dea:      	mov	dword ptr [ebp - 0x88], edx
 80c3df0:      	jne	0x80c3e65 <XMOB::ComAttack()+0xb5>
 80c3df2:      	movzx	eax, byte ptr [ecx + 0x4b4]
 80c3df9:      	cmp	al, 0x1
 80c3dfb:      	je	0x80c4150 <XMOB::ComAttack()+0x3a0>
 80c3e01:      	cmp	al, 0x2
 80c3e03:      	je	0x80c44d6 <XMOB::ComAttack()+0x726>
 80c3e09:      	mov	edi, dword ptr [ebp + 0x8]
 80c3e0c:      	mov	byte ptr [edi + 0x4e9], 0x0
 80c3e13:      	lea	esp, [ebp - 0xc]
 80c3e16:      	pop	ebx
 80c3e17:      	pop	esi
 80c3e18:      	pop	edi
 80c3e19:      	pop	ebp
 80c3e1a:      	ret
 80c3e1b:      	movzx	eax, byte ptr [edx + 0x8]
 80c3e1f:      	movzx	ecx, word ptr [edx + 0x2]
 80c3e23:      	mov	edx, dword ptr [edx + 0x4]
 80c3e26:      	mov	word ptr [ebp - 0x20], 0x3
 80c3e2c:      	mov	word ptr [ebp - 0x22], ax
 80c3e30:      	mov	word ptr [ebp - 0x1e], cx
 80c3e34:      	mov	dword ptr [ebp - 0x26], edx
 80c3e37:      	mov	dword ptr [esp + 0x14], 0x0
 80c3e3f:      	mov	dword ptr [esp + 0x10], 0x0
 80c3e47:      	mov	dword ptr [esp + 0x4], edx
 80c3e4b:      	mov	eax, dword ptr [ebp - 0x22]
 80c3e4e:      	mov	word ptr [esp + 0xc], cx
 80c3e53:      	mov	dword ptr [esp + 0x8], eax
 80c3e57:      	mov	edx, dword ptr [ebp + 0x8]
 80c3e5a:      	mov	dword ptr [esp], edx
 80c3e5d:      	call	0x80c3300 <XMOB::AddDamageList(XMOB_DAMAGE_KEY, unsigned short, bool)>
 80c3e62:      	mov	ecx, dword ptr [ebp + 0x8]
 80c3e65:      	mov	ebx, dword ptr [ebp - 0x88]
 80c3e6b:      	mov	byte ptr [ecx + 0x4e9], 0x1
 80c3e72:      	mov	esi, dword ptr [ebx]
 80c3e74:      	cmp	ebx, esi
 80c3e76:      	je	0x80c467f <XMOB::ComAttack()+0x8cf>
 80c3e7c:      	mov	dword ptr [ebp - 0x78], ebx
 80c3e7f:      	mov	dword ptr [ebp - 0x84], 0x270f
 80c3e89:      	mov	byte ptr [ebp - 0x73], 0x0
 80c3e8d:      	mov	word ptr [ebp - 0x72], 0x0
 80c3e93:      	jmp	0x80c3f1f <XMOB::ComAttack()+0x16f>
 80c3e98:      	cmp	al, 0x3
 80c3e9a:      	je	0x80c3fd0 <XMOB::ComAttack()+0x220>
 80c3ea0:      	mov	ecx, dword ptr [ebp + 0x8]
 80c3ea3:      	movzx	eax, byte ptr [ebp - 0x12]
 80c3ea7:      	movzx	edi, byte ptr [ebp - 0x11]
 80c3eab:      	cmp	byte ptr [ecx + 0x520], 0x0
 80c3eb2:      	mov	byte ptr [ebp - 0x89], al
 80c3eb8:      	movzx	edx, byte ptr [ecx + 0x4cb]
 80c3ebf:      	movzx	eax, byte ptr [ecx + 0x4cc]
 80c3ec6:      	jne	0x80c3f70 <XMOB::ComAttack()+0x1c0>
 80c3ecc:      	movzx	edx, dl
 80c3ecf:      	movzx	ecx, al
 80c3ed2:      	movzx	eax, byte ptr [ebp - 0x12]
 80c3ed6:      	mov	dword ptr [esp + 0xc], eax
 80c3eda:      	movzx	eax, byte ptr [ebp - 0x11]
 80c3ede:      	mov	dword ptr [esp + 0x4], ecx
 80c3ee2:      	mov	dword ptr [esp], edx
 80c3ee5:      	mov	dword ptr [esp + 0x8], eax
 80c3ee9:      	call	0x8090ee0 <xGetTileDistance(int, int, int, int)>
 80c3eee:      	movzx	eax, ax
 80c3ef1:      	cmp	dword ptr [ebp - 0x84], eax
 80c3ef7:      	jle	0x80c3f11 <XMOB::ComAttack()+0x161>
 80c3ef9:      	movzx	edx, byte ptr [ebx + 0x8]
 80c3efd:      	movzx	ebx, word ptr [ebx + 0x6]
 80c3f01:      	mov	dword ptr [ebp - 0x84], eax
 80c3f07:      	mov	dword ptr [ebp - 0x78], esi
 80c3f0a:      	mov	byte ptr [ebp - 0x73], dl
 80c3f0d:      	mov	word ptr [ebp - 0x72], bx
 80c3f11:      	mov	esi, dword ptr [esi]
 80c3f13:      	cmp	dword ptr [ebp - 0x88], esi
 80c3f19:      	je	0x80c3fe9 <XMOB::ComAttack()+0x239>
 80c3f1f:      	mov	ebx, dword ptr [esi + 0x8]
 80c3f22:      	movzx	eax, word ptr [ebx + 0x6]
 80c3f26:      	imul	edx, eax, 0x1da90
 80c3f2c:      	movzx	eax, byte ptr [ebx + 0x8]
 80c3f30:      	add	edx, dword ptr [0x91005dc]
 80c3f36:      	cmp	al, 0x2
 80c3f38:      	ja	0x80c3e98 <XMOB::ComAttack()+0xe8>
 80c3f3e:      	movzx	eax, al
 80c3f41:      	imul	eax, eax, 0x554
 80c3f47:      	movzx	eax, byte ptr [eax + edx + 0x731]
 80c3f4f:      	mov	byte ptr [ebp - 0x11], al
 80c3f52:      	movzx	eax, byte ptr [ebx + 0x8]
 80c3f56:      	imul	eax, eax, 0x554
 80c3f5c:      	movzx	eax, byte ptr [eax + edx + 0x732]
 80c3f64:      	mov	byte ptr [ebp - 0x12], al
 80c3f67:      	jmp	0x80c3ea0 <XMOB::ComAttack()+0xf0>
 80c3f6c:      	lea	esi, [esi + eiz]
 80c3f70:      	mov	eax, dword ptr [ecx + 0x510]
 80c3f76:      	mov	dword ptr [esp + 0xc], eax
 80c3f7a:      	mov	eax, dword ptr [ecx + 0x514]
 80c3f80:      	mov	dword ptr [esp + 0x10], eax
 80c3f84:      	mov	eax, dword ptr [ecx + 0x518]
 80c3f8a:      	mov	dword ptr [esp + 0x14], eax
 80c3f8e:      	mov	eax, dword ptr [ecx + 0x51c]
 80c3f94:      	mov	ecx, edi
 80c3f96:      	lea	edi, [ebp - 0x68]
 80c3f99:      	mov	dword ptr [esp + 0x18], eax
 80c3f9d:      	movzx	eax, byte ptr [ebp - 0x89]
 80c3fa4:      	mov	dword ptr [esp], edi
 80c3fa7:      	mov	dword ptr [esp + 0x8], eax
 80c3fab:      	movzx	eax, cl
 80c3fae:      	mov	dword ptr [esp + 0x4], eax
 80c3fb2:      	call	0x8090e00 <xGetTargetPosition(unsigned char, unsigned char, _RECT)>
 80c3fb7:      	mov	edx, dword ptr [ebp - 0x64]
 80c3fba:      	mov	eax, dword ptr [ebp - 0x68]
 80c3fbd:      	mov	ecx, edx
 80c3fbf:      	mov	edx, eax
 80c3fc1:      	sub	esp, 0x4
 80c3fc4:      	jmp	0x80c3ed2 <XMOB::ComAttack()+0x122>
 80c3fc9:      	lea	esi, [esi + eiz]
 80c3fd0:      	movzx	eax, byte ptr [edx + 0x8a]
 80c3fd7:      	mov	byte ptr [ebp - 0x11], al
 80c3fda:      	movzx	eax, byte ptr [edx + 0x8b]
 80c3fe1:      	mov	byte ptr [ebp - 0x12], al
 80c3fe4:      	jmp	0x80c3ea0 <XMOB::ComAttack()+0xf0>
 80c3fe9:      	movzx	eax, word ptr [ebp - 0x72]
 80c3fed:      	imul	esi, eax, 0x1da90
 80c3ff3:      	add	esi, dword ptr [0x91005dc]
 80c3ff9:      	cmp	byte ptr [ebp - 0x73], 0x2
 80c3ffd:      	jbe	0x80c412c <XMOB::ComAttack()+0x37c>
 80c4003:      	cmp	byte ptr [ebp - 0x73], 0x3
 80c4007:      	je	0x80c4588 <XMOB::ComAttack()+0x7d8>
 80c400d:      	mov	edi, dword ptr [ebp + 0x8]
 80c4010:      	movzx	ecx, byte ptr [ebp - 0x12]
 80c4014:      	movzx	ebx, byte ptr [ebp - 0x11]
 80c4018:      	cmp	byte ptr [edi + 0x520], 0x0
 80c401f:      	movzx	edx, byte ptr [edi + 0x4cb]
 80c4026:      	movzx	eax, byte ptr [edi + 0x4cc]
 80c402d:      	jne	0x80c43bc <XMOB::ComAttack()+0x60c>
 80c4033:      	movzx	edx, dl
 80c4036:      	movzx	ecx, al
 80c4039:      	movzx	eax, byte ptr [ebp - 0x12]
 80c403d:      	mov	dword ptr [esp + 0xc], eax
 80c4041:      	movzx	eax, byte ptr [ebp - 0x11]
 80c4045:      	mov	dword ptr [esp + 0x4], ecx
 80c4049:      	mov	dword ptr [esp], edx
 80c404c:      	mov	dword ptr [esp + 0x8], eax
 80c4050:      	call	0x8090ee0 <xGetTileDistance(int, int, int, int)>
 80c4055:      	mov	ecx, dword ptr [ebp + 0x8]
 80c4058:      	movzx	edx, word ptr [ecx + 0x12]
 80c405c:      	imul	edx, edx, 0x98
 80c4062:      	movzx	edx, word ptr [edx + 0x825cfc8]
 80c4069:      	cmp	ax, dx
 80c406c:      	jbe	0x80c420b <XMOB::ComAttack()+0x45b>
 80c4072:      	movzx	eax, dx
 80c4075:      	lea	ebx, [ebp - 0x11]
 80c4078:      	lea	esi, [ebp - 0x12]
 80c407b:      	mov	dword ptr [esp + 0x8], ebx
 80c407f:      	mov	dword ptr [esp + 0x10], eax
 80c4083:      	mov	dword ptr [esp + 0xc], esi
 80c4087:      	movzx	eax, byte ptr [ecx + 0x4cc]
 80c408e:      	mov	dword ptr [esp + 0x4], eax
 80c4092:      	movzx	eax, byte ptr [ecx + 0x4cb]
 80c4099:      	mov	dword ptr [esp], eax
 80c409c:      	call	0x80916f0 <xReturnTargetXY(int, int, unsigned char*, unsigned char*, unsigned short)>
 80c40a1:      	mov	dword ptr [esp + 0x14], 0x2
 80c40a9:      	mov	dword ptr [esp + 0x10], esi
 80c40ad:      	mov	dword ptr [esp + 0xc], ebx
 80c40b1:      	mov	ebx, dword ptr [ebp + 0x8]
 80c40b4:      	movzx	eax, byte ptr [ebx + 0x4cc]
 80c40bb:      	mov	dword ptr [esp + 0x8], eax
 80c40bf:      	movzx	eax, byte ptr [ebx + 0x4cb]
 80c40c6:      	mov	dword ptr [esp + 0x4], eax
 80c40ca:      	mov	eax, dword ptr [ebx + 0x4c4]
 80c40d0:      	mov	dword ptr [esp], eax
 80c40d3:      	call	0x80bfca0 <XMAP::CanGoCloser(unsigned char, unsigned char, unsigned char&, unsigned char&, CREATURE_MOVE_CHECK_TYPE)>
 80c40d8:      	movzx	eax, byte ptr [ebp - 0x11]
 80c40dc:      	test	al, al
 80c40de:      	jne	0x80c40ea <XMOB::ComAttack()+0x33a>
 80c40e0:      	cmp	byte ptr [ebp - 0x12], 0x0
 80c40e4:      	je	0x80c3dc8 <XMOB::ComAttack()+0x18>
 80c40ea:      	mov	esi, dword ptr [ebp + 0x8]
 80c40ed:      	movzx	eax, al
 80c40f0:      	movzx	edx, byte ptr [ebp - 0x12]
 80c40f4:      	mov	ecx, eax
 80c40f6:      	cmp	byte ptr [esi + 0x4cb], al
 80c40fc:      	mov	ebx, edx
 80c40fe:      	je	0x80c45a1 <XMOB::ComAttack()+0x7f1>
 80c4104:      	mov	edi, dword ptr [ebp + 0x8]
 80c4107:      	cmp	byte ptr [edi + 0x4c8], 0x0
 80c410e:      	je	0x80c45b2 <XMOB::ComAttack()+0x802>
 80c4114:      	mov	byte ptr [edi + 0x4c9], 0x1
 80c411b:      	mov	byte ptr [edi + 0x4cf], al
 80c4121:      	mov	byte ptr [edi + 0x4d0], dl
 80c4127:      	jmp	0x80c3dc8 <XMOB::ComAttack()+0x18>
 80c412c:      	movzx	eax, byte ptr [ebp - 0x73]
 80c4130:      	imul	eax, eax, 0x554
 80c4136:      	lea	eax, [eax + esi + 0x720]
 80c413d:      	movzx	edx, byte ptr [eax + 0x11]
 80c4141:      	mov	byte ptr [ebp - 0x11], dl
 80c4144:      	movzx	eax, byte ptr [eax + 0x12]
 80c4148:      	mov	byte ptr [ebp - 0x12], al
 80c414b:      	jmp	0x80c400d <XMOB::ComAttack()+0x25d>
 80c4150:      	movzx	edx, byte ptr [ecx + 0x4d7]
 80c4157:      	movzx	eax, byte ptr [ecx + 0x4d8]
 80c415e:      	mov	ebx, dword ptr [ecx + 0x4c4]
 80c4164:      	imul	edx, edx, 0x1580
 80c416a:      	imul	eax, eax, 0xac
 80c4170:      	lea	edx, [eax + edx]
 80c4173:      	lea	eax, [edx + ebx]
 80c4176:      	mov	edi, dword ptr [eax + 0x25b210]
 80c417c:      	test	edi, edi
 80c417e:      	je	0x80c41f9 <XMOB::ComAttack()+0x449>
 80c4180:      	mov	ecx, dword ptr [eax + 0x25b208]
 80c4186:      	lea	eax, [edx + ebx + 0x25b200]
 80c418d:      	cmp	eax, ecx
 80c418f:      	je	0x80c41f9 <XMOB::ComAttack()+0x449>
 80c4191:      	mov	eax, dword ptr [ecx + 0x14]
 80c4194:      	mov	edx, dword ptr [eax + 0x1aed0]
 80c419a:      	cmp	byte ptr [edx + 0x1], 0x4
 80c419e:      	jne	0x80c41c1 <XMOB::ComAttack()+0x411>
 80c41a0:      	cmp	byte ptr [eax + 0x1aed7], 0x1
 80c41a7:      	je	0x80c41c1 <XMOB::ComAttack()+0x411>
 80c41a9:      	cmp	word ptr [eax + 0x1af0c], 0x0
 80c41b1:      	jne	0x80c41c1 <XMOB::ComAttack()+0x411>
 80c41b3:      	cmp	word ptr [eax + 0x1af3a], 0x0
 80c41bb:      	je	0x80c3e1b <XMOB::ComAttack()+0x6b>
 80c41c1:      	mov	dword ptr [esp], ecx
 80c41c4:      	call	0x804cec8 <_ZSt18_Rb_tree_incrementPSt18_Rb_tree_node_base@plt>
 80c41c9:      	mov	ebx, dword ptr [ebp + 0x8]
 80c41cc:      	movzx	edx, byte ptr [ebx + 0x4d7]
 80c41d3:      	mov	ecx, eax
 80c41d5:      	movzx	eax, byte ptr [ebx + 0x4d8]
 80c41dc:      	imul	edx, edx, 0x1580
 80c41e2:      	imul	eax, eax, 0xac
 80c41e8:      	add	eax, dword ptr [ebx + 0x4c4]
 80c41ee:      	lea	eax, [eax + edx + 0x25b200]
 80c41f5:      	cmp	eax, ecx
 80c41f7:      	jne	0x80c4191 <XMOB::ComAttack()+0x3e1>
 80c41f9:      	mov	esi, dword ptr [ebp + 0x8]
 80c41fc:      	mov	byte ptr [esi + 0x4e9], 0x0
 80c4203:      	lea	esp, [ebp - 0xc]
 80c4206:      	pop	ebx
 80c4207:      	pop	esi
 80c4208:      	pop	edi
 80c4209:      	pop	ebp
 80c420a:      	ret
 80c420b:      	mov	edi, ecx
 80c420d:      	movzx	edx, word ptr [ecx]
 80c4210:      	mov	eax, dword ptr [edi + 0x2a4]
 80c4216:      	movzx	ecx, word ptr [ecx + 0x4f0]
 80c421d:      	mov	dword ptr [ebp - 0x58], eax
 80c4220:      	mov	eax, dword ptr [edi + 0x2a8]
 80c4226:      	mov	dword ptr [ebp - 0x54], eax
 80c4229:      	mov	eax, dword ptr [edi + 0x2ac]
 80c422f:      	mov	dword ptr [ebp - 0x50], eax
 80c4232:      	movzx	eax, word ptr [edi + 0x2b0]
 80c4239:      	mov	word ptr [ebp - 0x4c], ax
 80c423d:      	lea	eax, [ebp - 0x58]
 80c4240:      	mov	dword ptr [esp + 0x14], 0x0
 80c4248:      	mov	dword ptr [esp + 0x10], 0x4
 80c4250:      	mov	dword ptr [esp + 0xc], edx
 80c4254:      	mov	dword ptr [esp + 0x8], ecx
 80c4258:      	mov	dword ptr [esp + 0x4], eax
 80c425c:      	mov	eax, dword ptr [0x825aec0]
 80c4261:      	mov	dword ptr [esp], eax
 80c4264:      	call	0x807ab00 <CSkillDriver::CallPESkill(st_USkillEffectData, unsigned short, unsigned short, unsigned char, unsigned short)>
 80c4269:      	mov	edx, dword ptr [edi + 0x2b4]
 80c426f:      	movzx	eax, ax
 80c4272:      	movzx	ecx, word ptr [edi]
 80c4275:      	mov	dword ptr [ebp - 0x48], edx
 80c4278:      	mov	edx, dword ptr [edi + 0x2b8]
 80c427e:      	mov	dword ptr [ebp - 0x44], edx
 80c4281:      	mov	edx, dword ptr [edi + 0x2bc]
 80c4287:      	mov	dword ptr [ebp - 0x40], edx
 80c428a:      	movzx	edx, word ptr [edi + 0x2c0]
 80c4291:      	mov	word ptr [ebp - 0x3c], dx
 80c4295:      	mov	dword ptr [esp + 0x8], eax
 80c4299:      	lea	eax, [ebp - 0x48]
 80c429c:      	mov	dword ptr [esp + 0x14], 0x0
 80c42a4:      	mov	dword ptr [esp + 0x10], 0x4
 80c42ac:      	mov	dword ptr [esp + 0xc], ecx
 80c42b0:      	mov	dword ptr [esp + 0x4], eax
 80c42b4:      	mov	eax, dword ptr [0x825aec0]
 80c42b9:      	mov	dword ptr [esp], eax
 80c42bc:      	call	0x807ab00 <CSkillDriver::CallPESkill(st_USkillEffectData, unsigned short, unsigned short, unsigned char, unsigned short)>
 80c42c1:      	mov	edx, dword ptr [ebp + 0x8]
 80c42c4:      	movzx	eax, ax
 80c42c7:      	movzx	ebx, word ptr [esi + 0x2]
 80c42cb:      	movzx	ecx, byte ptr [edx + 0x11]
 80c42cf:      	mov	edi, edx
 80c42d1:      	mov	edx, dword ptr [edx + 0x304]
 80c42d7:      	mov	dword ptr [ebp - 0x38], edx
 80c42da:      	mov	edx, dword ptr [edi + 0x308]
 80c42e0:      	mov	dword ptr [ebp - 0x34], edx
 80c42e3:      	mov	edx, dword ptr [edi + 0x30c]
 80c42e9:      	mov	dword ptr [ebp - 0x30], edx
 80c42ec:      	movzx	edx, word ptr [edi + 0x310]
 80c42f3:      	mov	word ptr [ebp - 0x2c], dx
 80c42f7:      	mov	dword ptr [esp + 0x8], eax
 80c42fb:      	lea	eax, [ebp - 0x38]
 80c42fe:      	mov	dword ptr [esp + 0x14], 0x0
 80c4306:      	mov	dword ptr [esp + 0x10], ecx
 80c430a:      	mov	dword ptr [esp + 0xc], ebx
 80c430e:      	mov	dword ptr [esp + 0x4], eax
 80c4312:      	mov	eax, dword ptr [0x825aec0]
 80c4317:      	mov	dword ptr [esp], eax
 80c431a:      	call	0x807ab00 <CSkillDriver::CallPESkill(st_USkillEffectData, unsigned short, unsigned short, unsigned char, unsigned short)>
 80c431f:      	mov	ecx, dword ptr [ebp + 0x8]
 80c4322:      	movzx	eax, ax
 80c4325:      	mov	edx, dword ptr [0x91005f4]
 80c432b:      	sub	edx, dword ptr [ecx + 0x4ec]
 80c4331:      	cmp	edx, eax
 80c4333:      	jb	0x80c3dc8 <XMOB::ComAttack()+0x18>
 80c4339:      	mov	ebx, dword ptr [ebp + 0x8]
 80c433c:      	movzx	eax, byte ptr [ebp - 0x12]
 80c4340:      	movzx	edx, byte ptr [ebx + 0x4cc]
 80c4347:      	sub	eax, edx
 80c4349:      	mov	dword ptr [esp + 0x4], eax
 80c434d:      	movzx	edx, byte ptr [ebx + 0x4cb]
 80c4354:      	movzx	eax, byte ptr [ebp - 0x11]
 80c4358:      	sub	eax, edx
 80c435a:      	mov	dword ptr [esp], eax
 80c435d:      	call	0x8091080 <xReturnDirectionAtXY(int, int)>
 80c4362:      	movzx	eax, byte ptr [ebp - 0x12]
 80c4366:      	mov	dword ptr [esp + 0x10], eax
 80c436a:      	movzx	eax, byte ptr [ebp - 0x11]
 80c436e:      	mov	dword ptr [esp + 0xc], eax
 80c4372:      	movzx	eax, byte ptr [ebx + 0x4cc]
 80c4379:      	mov	dword ptr [esp + 0x8], eax
 80c437d:      	movzx	eax, byte ptr [ebx + 0x4cb]
 80c4384:      	mov	dword ptr [esp + 0x4], eax
 80c4388:      	mov	eax, dword ptr [esi + 0x1da6c]
 80c438e:      	mov	dword ptr [esp], eax
 80c4391:      	call	0x80bfad0 <XMAP::IsPossibilityAttack(unsigned char, unsigned char, unsigned char, unsigned char)>
 80c4396:      	test	al, al
 80c4398:      	jne	0x80c440f <XMOB::ComAttack()+0x65f>
 80c439a:      	mov	esi, dword ptr [ebp - 0x88]
 80c43a0:      	cmp	dword ptr [ebp - 0x78], esi
 80c43a3:      	jne	0x80c4699 <XMOB::ComAttack()+0x8e9>
 80c43a9:      	mov	eax, dword ptr [0x91005f4]
 80c43ae:      	mov	edx, dword ptr [ebp + 0x8]
 80c43b1:      	mov	dword ptr [edx + 0x4ec], eax
 80c43b7:      	jmp	0x80c3dc8 <XMOB::ComAttack()+0x18>
 80c43bc:      	mov	eax, dword ptr [edi + 0x510]
 80c43c2:      	lea	edx, [ebp - 0x70]
 80c43c5:      	mov	dword ptr [esp + 0xc], eax
 80c43c9:      	mov	eax, dword ptr [edi + 0x514]
 80c43cf:      	mov	dword ptr [esp + 0x10], eax
 80c43d3:      	mov	eax, dword ptr [edi + 0x518]
 80c43d9:      	mov	dword ptr [esp + 0x14], eax
 80c43dd:      	mov	eax, dword ptr [edi + 0x51c]
 80c43e3:      	mov	dword ptr [esp], edx
 80c43e6:      	mov	dword ptr [esp + 0x18], eax
 80c43ea:      	movzx	eax, cl
 80c43ed:      	mov	dword ptr [esp + 0x8], eax
 80c43f1:      	movzx	eax, bl
 80c43f4:      	mov	dword ptr [esp + 0x4], eax
 80c43f8:      	call	0x8090e00 <xGetTargetPosition(unsigned char, unsigned char, _RECT)>
 80c43fd:      	mov	edx, dword ptr [ebp - 0x6c]
 80c4400:      	mov	eax, dword ptr [ebp - 0x70]
 80c4403:      	mov	ecx, edx
 80c4405:      	mov	edx, eax
 80c4407:      	sub	esp, 0x4
 80c440a:      	jmp	0x80c4039 <XMOB::ComAttack()+0x289>
 80c440f:      	movzx	edx, word ptr [ebx + 0x32]
 80c4413:      	mov	eax, 0x1c2
 80c4418:      	movzx	esi, word ptr [ebp - 0x72]
 80c441c:      	movzx	edi, byte ptr [ebp - 0x73]
 80c4420:      	sub	eax, edx
 80c4422:      	push	eax
 80c4423:      	fild	dword ptr [esp]
 80c4426:      	add	esp, 0x4
 80c4429:      	fdiv	dword ptr [0x812dfb8]
 80c442f:      	fstp	dword ptr [ebp - 0x80]
 80c4432:      	mov	dword ptr [esp + 0x4], 0x28
 80c443a:      	mov	dword ptr [esp], 0x2
 80c4441:      	call	0x8091640 <Dice(int, int)>
 80c4446:      	push	eax
 80c4447:      	fild	dword ptr [esp]
 80c444a:      	add	esp, 0x4
 80c444d:      	fld	dword ptr [ebp - 0x80]
 80c4450:      	fucompp
 80c4452:      	fnstsw	ax
 80c4454:      	sahf
 80c4455:      	jae	0x80c44be <XMOB::ComAttack()+0x70e>
 80c4457:      	movzx	ecx, byte ptr [ebx + 0x504]
 80c445e:      	movzx	ebx, cl
 80c4461:      	imul	eax, ebx, 0x38
 80c4464:      	cmp	byte ptr [eax + 0x8257c3f], 0x0
 80c446b:      	je	0x80c470b <XMOB::ComAttack()+0x95b>
 80c4471:      	mov	eax, dword ptr [ebp + 0x8]
 80c4474:      	mov	byte ptr [ebp - 0x79], 0x4
 80c4478:      	movzx	eax, word ptr [eax]
 80c447b:      	mov	word ptr [ebp - 0x8c], ax
 80c4482:      	cmp	cl, 0x11
 80c4485:      	jne	0x80c4494 <XMOB::ComAttack()+0x6e4>
 80c4487:      	mov	edx, dword ptr [ebp + 0x8]
 80c448a:      	movzx	eax, word ptr [edx + 0x76]
 80c448e:      	cmp	ax, word ptr [edx + 0x7a]
 80c4492:      	jae	0x80c44be <XMOB::ComAttack()+0x70e>
 80c4494:      	movzx	eax, word ptr [ebp - 0x8c]
 80c449b:      	mov	dword ptr [esp + 0xc], eax
 80c449f:      	movzx	eax, byte ptr [ebp - 0x79]
 80c44a3:      	mov	dword ptr [esp + 0x4], ebx
 80c44a7:      	mov	dword ptr [esp + 0x8], eax
 80c44ab:      	mov	ecx, dword ptr [ebp + 0x8]
 80c44ae:      	mov	dword ptr [esp], ecx
 80c44b1:      	call	0x80c15b0 <XMOB::UseSkill(unsigned char, unsigned char, unsigned short)>
 80c44b6:      	test	al, al
 80c44b8:      	jne	0x80c43a9 <XMOB::ComAttack()+0x5f9>
 80c44be:      	mov	dword ptr [esp + 0x8], esi
 80c44c2:      	mov	dword ptr [esp + 0x4], edi
 80c44c6:      	mov	ebx, dword ptr [ebp + 0x8]
 80c44c9:      	mov	dword ptr [esp], ebx
 80c44cc:      	call	0x80c23b0 <XMOB::MeleeAttack(unsigned char, unsigned short)>
 80c44d1:      	jmp	0x80c43a9 <XMOB::ComAttack()+0x5f9>
 80c44d6:      	mov	edi, dword ptr [ebp + 0x8]
 80c44d9:      	movzx	edx, byte ptr [edi + 0x4d7]
 80c44e0:      	movzx	eax, byte ptr [edi + 0x4d8]
 80c44e7:      	mov	ebx, dword ptr [edi + 0x4c4]
 80c44ed:      	imul	edx, edx, 0x1580
 80c44f3:      	imul	eax, eax, 0xac
 80c44f9:      	lea	edx, [eax + edx]
 80c44fc:      	lea	eax, [edx + ebx]
 80c44ff:      	mov	esi, dword ptr [eax + 0x25b210]
 80c4505:      	test	esi, esi
 80c4507:      	je	0x80c41f9 <XMOB::ComAttack()+0x449>
 80c450d:      	mov	ecx, dword ptr [eax + 0x25b208]
 80c4513:      	lea	eax, [edx + ebx + 0x25b200]
 80c451a:      	cmp	eax, ecx
 80c451c:      	je	0x80c41f9 <XMOB::ComAttack()+0x449>
 80c4522:      	mov	eax, dword ptr [ecx + 0x14]
 80c4525:      	mov	edx, dword ptr [eax + 0x1aed0]
 80c452b:      	cmp	byte ptr [edx + 0x1], 0x4
 80c452f:      	jne	0x80c4548 <XMOB::ComAttack()+0x798>
 80c4531:      	cmp	byte ptr [eax + 0x1aed7], 0x1
 80c4538:      	je	0x80c4548 <XMOB::ComAttack()+0x798>
 80c453a:      	cmp	word ptr [eax + 0x1af3a], 0x0
 80c4542:      	je	0x80c46bc <XMOB::ComAttack()+0x90c>
 80c4548:      	mov	dword ptr [esp], ecx
 80c454b:      	call	0x804cec8 <_ZSt18_Rb_tree_incrementPSt18_Rb_tree_node_base@plt>
 80c4550:      	mov	edx, dword ptr [ebp + 0x8]
 80c4553:      	mov	ebx, dword ptr [ebp + 0x8]
 80c4556:      	mov	ecx, eax
 80c4558:      	movzx	eax, byte ptr [edx + 0x4d8]
 80c455f:      	movzx	edx, byte ptr [edx + 0x4d7]
 80c4566:      	imul	eax, eax, 0xac
 80c456c:      	imul	edx, edx, 0x1580
 80c4572:      	add	eax, dword ptr [ebx + 0x4c4]
 80c4578:      	lea	eax, [eax + edx + 0x25b200]
 80c457f:      	cmp	eax, ecx
 80c4581:      	jne	0x80c4522 <XMOB::ComAttack()+0x772>
 80c4583:      	jmp	0x80c41f9 <XMOB::ComAttack()+0x449>
 80c4588:      	movzx	eax, byte ptr [esi + 0x8a]
 80c458f:      	mov	byte ptr [ebp - 0x11], al
 80c4592:      	movzx	eax, byte ptr [esi + 0x8b]
 80c4599:      	mov	byte ptr [ebp - 0x12], al
 80c459c:      	jmp	0x80c400d <XMOB::ComAttack()+0x25d>
 80c45a1:      	cmp	byte ptr [esi + 0x4cc], dl
 80c45a7:      	jne	0x80c4104 <XMOB::ComAttack()+0x354>
 80c45ad:      	jmp	0x80c3dc8 <XMOB::ComAttack()+0x18>
 80c45b2:      	mov	byte ptr [edi + 0x4cd], al
 80c45b8:      	movzx	eax, byte ptr [edi + 0x50]
 80c45bc:      	mov	byte ptr [edi + 0x4ce], dl
 80c45c2:      	mov	byte ptr [edi + 0x4d3], 0x0
 80c45c9:      	mov	byte ptr [edi + 0x4c8], 0x1
 80c45d0:      	mov	byte ptr [edi + 0x4d4], al
 80c45d6:      	mov	eax, dword ptr [0x91005f4]
 80c45db:      	mov	byte ptr [edi + 0x4c9], 0x0
 80c45e2:      	mov	dword ptr [edi + 0x4e0], eax
 80c45e8:      	mov	dword ptr [esp + 0x20], eax
 80c45ec:      	movzx	eax, bl
 80c45ef:      	mov	dword ptr [esp + 0x1c], eax
 80c45f3:      	movzx	eax, cl
 80c45f6:      	mov	dword ptr [esp + 0x18], eax
 80c45fa:      	movzx	eax, byte ptr [edi + 0x4cc]
 80c4601:      	mov	dword ptr [esp + 0x14], eax
 80c4605:      	movzx	eax, byte ptr [edi + 0x4cb]
 80c460c:      	mov	dword ptr [esp + 0x10], eax
 80c4610:      	movzx	eax, byte ptr [edi + 0x4d4]
 80c4617:      	mov	dword ptr [esp + 0xc], eax
 80c461b:      	movzx	eax, word ptr [edi]
 80c461e:      	mov	dword ptr [esp + 0x4], 0x4
 80c4626:      	mov	dword ptr [esp], 0x8252a20
 80c462d:      	mov	dword ptr [esp + 0x8], eax
 80c4631:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c4636:      	mov	dword ptr [esp + 0x18], 0x2
 80c463e:      	mov	dword ptr [esp + 0x14], 0x2
 80c4646:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c464e:      	movzx	eax, byte ptr [edi + 0x4d8]
 80c4655:      	mov	dword ptr [esp + 0xc], eax
 80c4659:      	movzx	eax, byte ptr [edi + 0x4d7]
 80c4660:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c4668:      	mov	dword ptr [esp + 0x8], eax
 80c466c:      	mov	eax, dword ptr [edi + 0x4c4]
 80c4672:      	mov	dword ptr [esp], eax
 80c4675:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c467a:      	jmp	0x80c3dc8 <XMOB::ComAttack()+0x18>
 80c467f:      	mov	esi, dword ptr [0x91005dc]
 80c4685:      	xor	eax, eax
 80c4687:      	mov	dword ptr [ebp - 0x78], ebx
 80c468a:      	mov	byte ptr [ebp - 0x73], 0x0
 80c468e:      	mov	word ptr [ebp - 0x72], 0x0
 80c4694:      	jmp	0x80c4130 <XMOB::ComAttack()+0x380>
 80c4699:      	mov	edi, dword ptr [ebp - 0x78]
 80c469c:      	mov	eax, dword ptr [edi + 0x8]
 80c469f:      	mov	dword ptr [esp], eax
 80c46a2:      	call	0x804c628 <_ZdlPv@plt>
 80c46a7:      	mov	dword ptr [esp], edi
 80c46aa:      	call	0x804ca08 <_ZNSt15_List_node_base6unhookEv@plt>
 80c46af:      	mov	dword ptr [esp], edi
 80c46b2:      	call	0x804c628 <_ZdlPv@plt>
 80c46b7:      	jmp	0x80c43a9 <XMOB::ComAttack()+0x5f9>
 80c46bc:      	movzx	eax, byte ptr [edx + 0x8]
 80c46c0:      	movzx	ecx, word ptr [edx + 0x2]
 80c46c4:      	mov	edx, dword ptr [edx + 0x4]
 80c46c7:      	mov	word ptr [ebp - 0x16], 0x3
 80c46cd:      	mov	word ptr [ebp - 0x18], ax
 80c46d1:      	mov	word ptr [ebp - 0x14], cx
 80c46d5:      	mov	dword ptr [ebp - 0x1c], edx
 80c46d8:      	mov	dword ptr [esp + 0x14], 0x0
 80c46e0:      	mov	dword ptr [esp + 0x10], 0x0
 80c46e8:      	mov	dword ptr [esp + 0x4], edx
 80c46ec:      	mov	eax, dword ptr [ebp - 0x18]
 80c46ef:      	mov	word ptr [esp + 0xc], cx
 80c46f4:      	mov	dword ptr [esp + 0x8], eax
 80c46f8:      	mov	eax, dword ptr [ebp + 0x8]
 80c46fb:      	mov	dword ptr [esp], eax
 80c46fe:      	call	0x80c3300 <XMOB::AddDamageList(XMOB_DAMAGE_KEY, unsigned short, bool)>
 80c4703:      	mov	ecx, dword ptr [ebp + 0x8]
 80c4706:      	jmp	0x80c3e65 <XMOB::ComAttack()+0xb5>
 80c470b:      	test	si, si
 80c470e:      	mov	word ptr [ebp - 0x8c], si
 80c4715:      	je	0x80c44be <XMOB::ComAttack()+0x70e>
 80c471b:      	mov	edx, edi
 80c471d:      	mov	byte ptr [ebp - 0x79], dl
 80c4720:      	jmp	0x80c4482 <XMOB::ComAttack()+0x6d2>
 80c4725:      	mov	dword ptr [esp], eax
 80c4728:      	call	0x804d058 <_Unwind_Resume@plt>
 80c472d:      	jmp	0x80c4725 <XMOB::ComAttack()+0x975>
 80c472f:      	nop

