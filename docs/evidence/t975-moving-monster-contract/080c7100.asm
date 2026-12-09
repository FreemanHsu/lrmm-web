080c7100 <XMOB::Com()>:
 80c7100:      	push	ebp
 80c7101:      	mov	ebp, esp
 80c7103:      	push	edi
 80c7104:      	push	esi
 80c7105:      	push	ebx
 80c7106:      	sub	esp, 0x3c
 80c7109:      	mov	eax, dword ptr [ebp + 0x8]
 80c710c:      	mov	esi, eax
 80c710e:      	movzx	bx, byte ptr [eax + 0x4d4]
 80c7116:      	add	esi, 0x4
 80c7119:      	mov	dword ptr [esp + 0x4], 0xb
 80c7121:      	mov	dword ptr [esp], esi
 80c7124:      	call	0x8093fa0 <XHENCH_INFO::IsEffect(int)>
 80c7129:      	test	al, al
 80c712b:      	jne	0x80c7528 <XMOB::Com()+0x428>
 80c7131:      	mov	eax, dword ptr [ebp + 0x8]
 80c7134:      	cmp	byte ptr [eax + 0x2e], 0x1
 80c7138:      	mov	byte ptr [eax + 0x4d4], bl
 80c713e:      	je	0x80c7158 <XMOB::Com()+0x58>
 80c7140:      	mov	dword ptr [esp + 0x4], 0x4
 80c7148:      	mov	dword ptr [esp], esi
 80c714b:      	call	0x8093fa0 <XHENCH_INFO::IsEffect(int)>
 80c7150:      	test	al, al
 80c7152:      	je	0x80c7440 <XMOB::Com()+0x340>
 80c7158:      	mov	edi, dword ptr [ebp + 0x8]
 80c715b:      	movzx	eax, byte ptr [edi + 0x4cd]
 80c7162:      	cmp	al, byte ptr [edi + 0x4cb]
 80c7168:      	je	0x80c7423 <XMOB::Com()+0x323>
 80c716e:      	mov	ecx, dword ptr [ebp + 0x8]
 80c7171:      	mov	eax, dword ptr [0x91005f4]
 80c7176:      	movzx	edx, byte ptr [ecx + 0x4cc]
 80c717d:      	mov	ebx, ecx
 80c717f:      	mov	dword ptr [ecx + 0x4e0], eax
 80c7185:      	movzx	ecx, byte ptr [ecx + 0x4cb]
 80c718c:      	mov	dword ptr [esp + 0x20], eax
 80c7190:      	mov	dword ptr [esp + 0x1c], edx
 80c7194:      	mov	dword ptr [esp + 0x18], ecx
 80c7198:      	mov	dword ptr [esp + 0x14], edx
 80c719c:      	mov	dword ptr [esp + 0x10], ecx
 80c71a0:      	movzx	eax, byte ptr [ebx + 0x4d4]
 80c71a7:      	mov	dword ptr [esp + 0xc], eax
 80c71ab:      	movzx	eax, word ptr [ebx]
 80c71ae:      	mov	dword ptr [esp + 0x4], 0x4
 80c71b6:      	mov	dword ptr [esp], 0x8252a20
 80c71bd:      	mov	dword ptr [esp + 0x8], eax
 80c71c1:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c71c6:      	mov	dword ptr [esp + 0x18], 0x2
 80c71ce:      	mov	dword ptr [esp + 0x14], 0x2
 80c71d6:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c71de:      	movzx	eax, byte ptr [ebx + 0x4d8]
 80c71e5:      	mov	dword ptr [esp + 0xc], eax
 80c71e9:      	movzx	eax, byte ptr [ebx + 0x4d7]
 80c71f0:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c71f8:      	mov	dword ptr [esp + 0x8], eax
 80c71fc:      	mov	eax, dword ptr [ebx + 0x4c4]
 80c7202:      	mov	dword ptr [esp], eax
 80c7205:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c720a:      	mov	edi, dword ptr [ebp + 0x8]
 80c720d:      	mov	byte ptr [edi + 0x4d5], 0x0
 80c7214:      	mov	byte ptr [edi + 0x4d6], 0x0
 80c721b:      	mov	byte ptr [edi + 0x4d3], 0x0
 80c7222:      	mov	eax, dword ptr [0x91005f4]
 80c7227:      	mov	byte ptr [edi + 0x4c8], 0x0
 80c722e:      	mov	byte ptr [edi + 0x4c9], 0x0
 80c7235:      	mov	dword ptr [edi + 0x4dc], eax
 80c723b:      	mov	eax, dword ptr [ebp + 0x8]
 80c723e:      	cmp	byte ptr [eax + 0x2e], 0x1
 80c7242:      	je	0x80c7480 <XMOB::Com()+0x380>
 80c7248:      	movzx	edx, word ptr [eax + 0x4b0]
 80c724f:      	mov	ebx, eax
 80c7251:      	cmp	dx, -0x1
 80c7255:      	je	0x80c7410 <XMOB::Com()+0x310>
 80c725b:      	movzx	edx, dx
 80c725e:      	movzx	ecx, byte ptr [ebx + 0x4e8]
 80c7265:      	imul	edx, edx, 0x34
 80c7268:      	mov	eax, dword ptr [eax + 0x4c4]
 80c726e:      	add	edx, ecx
 80c7270:      	mov	edx, dword ptr [eax + 4*edx + 0x286278]
 80c7277:      	test	edx, edx
 80c7279:      	je	0x80c7410 <XMOB::Com()+0x310>
 80c727f:      	mov	eax, dword ptr [0x91005f4]
 80c7284:      	sub	eax, dword ptr [ebx + 0x4ec]
 80c728a:      	cmp	edx, eax
 80c728c:      	jae	0x80c7410 <XMOB::Com()+0x310>
 80c7292:      	mov	byte ptr [ebx + 0x2e], 0x1
 80c7296:      	movzx	eax, byte ptr [ebx + 0x4cd]
 80c729d:      	mov	ecx, dword ptr [0x91005f4]
 80c72a3:      	cmp	al, byte ptr [ebx + 0x4cb]
 80c72a9:      	mov	dword ptr [ebx + 0x4f4], ecx
 80c72af:      	je	0x80c7592 <XMOB::Com()+0x492>
 80c72b5:      	mov	edi, dword ptr [ebp + 0x8]
 80c72b8:      	movzx	eax, byte ptr [edi + 0x4cc]
 80c72bf:      	movzx	edx, byte ptr [edi + 0x4cb]
 80c72c6:      	mov	dword ptr [edi + 0x4e0], ecx
 80c72cc:      	mov	dword ptr [esp + 0x20], ecx
 80c72d0:      	mov	dword ptr [esp + 0x1c], eax
 80c72d4:      	mov	dword ptr [esp + 0x18], edx
 80c72d8:      	mov	dword ptr [esp + 0x14], eax
 80c72dc:      	mov	dword ptr [esp + 0x10], edx
 80c72e0:      	movzx	eax, byte ptr [edi + 0x4d4]
 80c72e7:      	mov	dword ptr [esp + 0xc], eax
 80c72eb:      	movzx	eax, word ptr [edi]
 80c72ee:      	mov	dword ptr [esp + 0x4], 0x4
 80c72f6:      	mov	dword ptr [esp], 0x8252a20
 80c72fd:      	mov	dword ptr [esp + 0x8], eax
 80c7301:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c7306:      	mov	dword ptr [esp + 0x18], 0x2
 80c730e:      	mov	dword ptr [esp + 0x14], 0x2
 80c7316:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c731e:      	movzx	eax, byte ptr [edi + 0x4d8]
 80c7325:      	mov	dword ptr [esp + 0xc], eax
 80c7329:      	movzx	eax, byte ptr [edi + 0x4d7]
 80c7330:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c7338:      	mov	dword ptr [esp + 0x8], eax
 80c733c:      	mov	eax, dword ptr [edi + 0x4c4]
 80c7342:      	mov	dword ptr [esp], eax
 80c7345:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c734a:      	mov	eax, dword ptr [ebp + 0x8]
 80c734d:      	mov	byte ptr [eax + 0x4d5], 0x0
 80c7354:      	mov	byte ptr [eax + 0x4d6], 0x0
 80c735b:      	mov	byte ptr [eax + 0x4d3], 0x0
 80c7362:      	mov	edx, dword ptr [ebp + 0x8]
 80c7365:      	mov	byte ptr [eax + 0x4c8], 0x0
 80c736c:      	mov	byte ptr [eax + 0x4c9], 0x0
 80c7373:      	mov	eax, dword ptr [0x91005f4]
 80c7378:      	mov	dword ptr [edx + 0x4dc], eax
 80c737e:      	mov	dword ptr [esp + 0x1c], 0x0
 80c7386:      	mov	dword ptr [esp + 0x18], 0x0
 80c738e:      	movzx	eax, byte ptr [edx + 0x4cc]
 80c7395:      	mov	dword ptr [esp + 0x14], eax
 80c7399:      	movzx	eax, byte ptr [edx + 0x4cb]
 80c73a0:      	mov	dword ptr [esp + 0xc], 0x1
 80c73a8:      	mov	dword ptr [esp + 0x10], eax
 80c73ac:      	movzx	eax, word ptr [edx]
 80c73af:      	mov	dword ptr [esp + 0x4], 0x4
 80c73b7:      	mov	dword ptr [esp], 0x8252a20
 80c73be:      	mov	dword ptr [esp + 0x8], eax
 80c73c2:      	call	0x80ce2b0 <MakeCreatureChangeStatePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned int, unsigned char)>
 80c73c7:      	mov	ecx, dword ptr [ebp + 0x8]
 80c73ca:      	mov	dword ptr [esp + 0x18], 0x2
 80c73d2:      	mov	dword ptr [esp + 0x14], 0x2
 80c73da:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c73e2:      	movzx	eax, byte ptr [ecx + 0x4d8]
 80c73e9:      	mov	dword ptr [esp + 0xc], eax
 80c73ed:      	movzx	eax, byte ptr [ecx + 0x4d7]
 80c73f4:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c73fc:      	mov	dword ptr [esp + 0x8], eax
 80c7400:      	mov	eax, dword ptr [ecx + 0x4c4]
 80c7406:      	mov	dword ptr [esp], eax
 80c7409:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c740e:      	nop
 80c7410:      	mov	ebx, dword ptr [ebp + 0x8]
 80c7413:      	mov	dword ptr [esp], ebx
 80c7416:      	call	0x80c2da0 <XMOB::ComSkillEffectTime()>
 80c741b:      	add	esp, 0x3c
 80c741e:      	pop	ebx
 80c741f:      	pop	esi
 80c7420:      	pop	edi
 80c7421:      	pop	ebp
 80c7422:      	ret
 80c7423:      	mov	edx, dword ptr [ebp + 0x8]
 80c7426:      	movzx	eax, byte ptr [edx + 0x4ce]
 80c742d:      	cmp	al, byte ptr [edx + 0x4cc]
 80c7433:      	jne	0x80c716e <XMOB::Com()+0x6e>
 80c7439:      	jmp	0x80c720a <XMOB::Com()+0x10a>
 80c743e:      	nop
 80c7440:      	mov	edx, dword ptr [ebp + 0x8]
 80c7443:      	cmp	byte ptr [edx + 0x4b3], 0x2
 80c744a:      	je	0x80c7464 <XMOB::Com()+0x364>
 80c744c:      	cmp	byte ptr [edx + 0x4c8], 0x0
 80c7453:      	jne	0x80c75aa <XMOB::Com()+0x4aa>
 80c7459:      	mov	ebx, dword ptr [ebp + 0x8]
 80c745c:      	mov	dword ptr [esp], ebx
 80c745f:      	call	0x80c4730 <XMOB::ComRandomMove()>
 80c7464:      	mov	edi, dword ptr [ebp + 0x8]
 80c7467:      	mov	dword ptr [esp], edi
 80c746a:      	call	0x80c3db0 <XMOB::ComAttack()>
 80c746f:      	mov	eax, dword ptr [ebp + 0x8]
 80c7472:      	cmp	byte ptr [eax + 0x2e], 0x1
 80c7476:      	jne	0x80c7248 <XMOB::Com()+0x148>
 80c747c:      	lea	esi, [esi + eiz]
 80c7480:      	mov	edx, eax
 80c7482:      	mov	eax, dword ptr [0x91005f4]
 80c7487:      	sub	eax, dword ptr [edx + 0x4f4]
 80c748d:      	cmp	eax, 0x1387
 80c7492:      	jbe	0x80c7410 <XMOB::Com()+0x310>
 80c7498:      	mov	eax, dword ptr [edx + 0x4fc]
 80c749e:      	mov	edi, edx
 80c74a0:      	add	edi, 0x4fc
 80c74a6:      	mov	byte ptr [edx + 0x4], 0x0
 80c74aa:      	cmp	eax, edi
 80c74ac:      	je	0x80c74d5 <XMOB::Com()+0x3d5>
 80c74ae:      	mov	esi, eax
 80c74b0:      	mov	eax, dword ptr [eax + 0x8]
 80c74b3:      	mov	dword ptr [esp], eax
 80c74b6:      	call	0x804c628 <_ZdlPv@plt>
 80c74bb:      	mov	ebx, dword ptr [esi]
 80c74bd:      	mov	dword ptr [esp], esi
 80c74c0:      	call	0x804ca08 <_ZNSt15_List_node_base6unhookEv@plt>
 80c74c5:      	mov	dword ptr [esp], esi
 80c74c8:      	call	0x804c628 <_ZdlPv@plt>
 80c74cd:      	cmp	ebx, edi
 80c74cf:      	mov	esi, ebx
 80c74d1:      	mov	eax, ebx
 80c74d3:      	jne	0x80c74b0 <XMOB::Com()+0x3b0>
 80c74d5:      	mov	eax, dword ptr [edi]
 80c74d7:      	cmp	edi, eax
 80c74d9:      	jne	0x80c74e2 <XMOB::Com()+0x3e2>
 80c74db:      	jmp	0x80c74f0 <XMOB::Com()+0x3f0>
 80c74dd:      	lea	esi, [esi]
 80c74e0:      	mov	eax, ebx
 80c74e2:      	mov	ebx, dword ptr [eax]
 80c74e4:      	mov	dword ptr [esp], eax
 80c74e7:      	call	0x804c628 <_ZdlPv@plt>
 80c74ec:      	cmp	ebx, edi
 80c74ee:      	jne	0x80c74e0 <XMOB::Com()+0x3e0>
 80c74f0:      	mov	ecx, dword ptr [ebp + 0x8]
 80c74f3:      	mov	dword ptr [edi], edi
 80c74f5:      	mov	dword ptr [edi + 0x4], edi
 80c74f8:      	movzx	eax, byte ptr [ecx + 0x4e8]
 80c74ff:      	mov	dword ptr [esp + 0xc], eax
 80c7503:      	movzx	eax, word ptr [ecx + 0x4e4]
 80c750a:      	mov	dword ptr [esp + 0x8], eax
 80c750e:      	movzx	eax, word ptr [ecx]
 80c7511:      	mov	dword ptr [esp + 0x4], eax
 80c7515:      	mov	eax, dword ptr [ecx + 0x4c4]
 80c751b:      	mov	dword ptr [esp], eax
 80c751e:      	call	0x80d7390 <X_ZONE::RemoveMyMob(unsigned short, unsigned short, unsigned short)>
 80c7523:      	jmp	0x80c7410 <XMOB::Com()+0x310>
 80c7528:      	mov	edi, dword ptr [ebp + 0x8]
 80c752b:      	mov	ecx, dword ptr [ebp + 0x8]
 80c752e:      	mov	eax, dword ptr [edi + 0x2e4]
 80c7534:      	movzx	edx, word ptr [ecx]
 80c7537:      	movzx	ecx, word ptr [ecx + 0x52]
 80c753b:      	mov	dword ptr [ebp - 0x1c], eax
 80c753e:      	mov	eax, dword ptr [edi + 0x2e8]
 80c7544:      	mov	dword ptr [ebp - 0x18], eax
 80c7547:      	mov	eax, dword ptr [edi + 0x2ec]
 80c754d:      	mov	dword ptr [ebp - 0x14], eax
 80c7550:      	movzx	eax, word ptr [edi + 0x2f0]
 80c7557:      	mov	dword ptr [esp + 0x14], 0x0
 80c755f:      	mov	dword ptr [esp + 0x10], 0x4
 80c7567:      	mov	dword ptr [esp + 0xc], edx
 80c756b:      	mov	word ptr [ebp - 0x10], ax
 80c756f:      	lea	eax, [ebp - 0x1c]
 80c7572:      	mov	dword ptr [esp + 0x4], eax
 80c7576:      	mov	eax, dword ptr [0x825aec0]
 80c757b:      	mov	dword ptr [esp + 0x8], ecx
 80c757f:      	mov	dword ptr [esp], eax
 80c7582:      	call	0x807ab00 <CSkillDriver::CallPESkill(st_USkillEffectData, unsigned short, unsigned short, unsigned char, unsigned short)>
 80c7587:      	movzx	ax, al
 80c758b:      	add	ebx, eax
 80c758d:      	jmp	0x80c7131 <XMOB::Com()+0x31>
 80c7592:      	movzx	eax, byte ptr [ebx + 0x4ce]
 80c7599:      	cmp	al, byte ptr [ebx + 0x4cc]
 80c759f:      	jne	0x80c72b5 <XMOB::Com()+0x1b5>
 80c75a5:      	jmp	0x80c734a <XMOB::Com()+0x24a>
 80c75aa:      	mov	dword ptr [esp], edx
 80c75ad:      	call	0x80c4e40 <XMOB::ComPathFinder()>
 80c75b2:      	mov	ecx, dword ptr [ebp + 0x8]
 80c75b5:      	mov	dword ptr [esp], ecx
 80c75b8:      	call	0x80c4b60 <XMOB::ComPathMover()>
 80c75bd:      	jmp	0x80c7459 <XMOB::Com()+0x359>
 80c75c2:      	mov	dword ptr [esp], eax
 80c75c5:      	call	0x804d058 <_Unwind_Resume@plt>
 80c75ca:      	nop
 80c75cb:      	nop
 80c75cc:      	nop
 80c75cd:      	nop
 80c75ce:      	nop
 80c75cf:      	nop

