080c4730 <XMOB::ComRandomMove()>:
 80c4730:      	push	ebp
 80c4731:      	mov	ebp, esp
 80c4733:      	sub	esp, 0x48
 80c4736:      	mov	dword ptr [ebp - 0x8], esi
 80c4739:      	mov	esi, dword ptr [ebp + 0x8]
 80c473c:      	mov	dword ptr [ebp - 0xc], ebx
 80c473f:      	mov	dword ptr [ebp - 0x4], edi
 80c4742:      	cmp	byte ptr [esi + 0x4e9], 0x0
 80c4749:      	jne	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c474b:      	cmp	byte ptr [esi + 0x4c8], 0x0
 80c4752:      	je	0x80c4761 <XMOB::ComRandomMove()+0x31>
 80c4754:      	mov	ebx, dword ptr [ebp - 0xc]
 80c4757:      	mov	esi, dword ptr [ebp - 0x8]
 80c475a:      	mov	edi, dword ptr [ebp - 0x4]
 80c475d:      	mov	esp, ebp
 80c475f:      	pop	ebp
 80c4760:      	ret
 80c4761:      	mov	ebx, dword ptr [0x91005f4]
 80c4767:      	sub	ebx, dword ptr [esi + 0x4e0]
 80c476d:      	call	0x804cf18 <rand@plt>
 80c4772:      	mov	edx, 0x4180d4e3
 80c4777:      	mov	edi, eax
 80c4779:      	imul	edx
 80c477b:      	mov	ecx, edi
 80c477d:      	sar	ecx, 0x1f
 80c4780:      	sar	edx, 0x9
 80c4783:      	sub	edx, ecx
 80c4785:      	imul	edx, edx, 0x7d1
 80c478b:      	sub	edi, edx
 80c478d:      	lea	eax, [edi + 0xbb8]
 80c4793:      	cmp	ebx, eax
 80c4795:      	jbe	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c4797:      	movzx	bx, byte ptr [esi + 0x4cb]
 80c479f:      	mov	dword ptr [esp], 0x11
 80c47a6:      	call	0x807fd00 <GetRandom(unsigned int)>
 80c47ab:      	lea	edi, [ebx + eax - 0x8]
 80c47af:      	movzx	bx, byte ptr [esi + 0x4cc]
 80c47b7:      	mov	dword ptr [esp], 0x11
 80c47be:      	call	0x807fd00 <GetRandom(unsigned int)>
 80c47c3:      	test	di, di
 80c47c6:      	lea	eax, [ebx + eax - 0x8]
 80c47ca:      	js	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c47cc:      	test	ax, ax
 80c47cf:      	js	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c47d1:      	cmp	di, 0xff
 80c47d6:      	jg	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c47dc:      	cmp	ax, 0xff
 80c47e0:      	jg	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c47e6:      	mov	byte ptr [ebp - 0xe], al
 80c47e9:      	lea	eax, [ebp - 0xe]
 80c47ec:      	mov	edx, edi
 80c47ee:      	mov	dword ptr [esp + 0x10], eax
 80c47f2:      	lea	eax, [ebp - 0xd]
 80c47f5:      	mov	byte ptr [ebp - 0xd], dl
 80c47f8:      	mov	dword ptr [esp + 0x14], 0x2
 80c4800:      	mov	dword ptr [esp + 0xc], eax
 80c4804:      	movzx	eax, byte ptr [esi + 0x4cc]
 80c480b:      	mov	dword ptr [esp + 0x8], eax
 80c480f:      	movzx	eax, byte ptr [esi + 0x4cb]
 80c4816:      	mov	dword ptr [esp + 0x4], eax
 80c481a:      	mov	eax, dword ptr [esi + 0x4c4]
 80c4820:      	mov	dword ptr [esp], eax
 80c4823:      	call	0x80bfca0 <XMAP::CanGoCloser(unsigned char, unsigned char, unsigned char&, unsigned char&, CREATURE_MOVE_CHECK_TYPE)>
 80c4828:      	test	al, al
 80c482a:      	je	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c4830:      	cmp	byte ptr [esi + 0x4b3], 0x1
 80c4837:      	je	0x80c494c <XMOB::ComRandomMove()+0x21c>
 80c483d:      	movzx	eax, byte ptr [ebp - 0xd]
 80c4841:      	movzx	edx, byte ptr [ebp - 0xe]
 80c4845:      	cmp	byte ptr [esi + 0x4cb], al
 80c484b:      	mov	ecx, eax
 80c484d:      	mov	ebx, edx
 80c484f:      	je	0x80c4872 <XMOB::ComRandomMove()+0x142>
 80c4851:      	cmp	byte ptr [esi + 0x4c8], 0x0
 80c4858:      	je	0x80c487f <XMOB::ComRandomMove()+0x14f>
 80c485a:      	mov	byte ptr [esi + 0x4c9], 0x1
 80c4861:      	mov	byte ptr [esi + 0x4cf], al
 80c4867:      	mov	byte ptr [esi + 0x4d0], dl
 80c486d:      	jmp	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c4872:      	cmp	byte ptr [esi + 0x4cc], dl
 80c4878:      	jne	0x80c4851 <XMOB::ComRandomMove()+0x121>
 80c487a:      	jmp	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c487f:      	mov	byte ptr [esi + 0x4cd], al
 80c4885:      	movzx	eax, byte ptr [esi + 0x50]
 80c4889:      	mov	byte ptr [esi + 0x4ce], dl
 80c488f:      	mov	byte ptr [esi + 0x4d3], 0x0
 80c4896:      	mov	byte ptr [esi + 0x4c8], 0x1
 80c489d:      	mov	byte ptr [esi + 0x4d4], al
 80c48a3:      	mov	eax, dword ptr [0x91005f4]
 80c48a8:      	mov	byte ptr [esi + 0x4c9], 0x0
 80c48af:      	mov	dword ptr [esi + 0x4e0], eax
 80c48b5:      	mov	dword ptr [esp + 0x20], eax
 80c48b9:      	movzx	eax, bl
 80c48bc:      	mov	dword ptr [esp + 0x1c], eax
 80c48c0:      	movzx	eax, cl
 80c48c3:      	mov	dword ptr [esp + 0x18], eax
 80c48c7:      	movzx	eax, byte ptr [esi + 0x4cc]
 80c48ce:      	mov	dword ptr [esp + 0x14], eax
 80c48d2:      	movzx	eax, byte ptr [esi + 0x4cb]
 80c48d9:      	mov	dword ptr [esp + 0x10], eax
 80c48dd:      	movzx	eax, byte ptr [esi + 0x4d4]
 80c48e4:      	mov	dword ptr [esp + 0xc], eax
 80c48e8:      	movzx	eax, word ptr [esi]
 80c48eb:      	mov	dword ptr [esp + 0x4], 0x4
 80c48f3:      	mov	dword ptr [esp], 0x8252a20
 80c48fa:      	mov	dword ptr [esp + 0x8], eax
 80c48fe:      	call	0x80ce5e0 <MakeCreatureMovePacket(XPACKET*, unsigned char, unsigned short, unsigned char, unsigned char, unsigned char, unsigned char, unsigned char, unsigned int)>
 80c4903:      	mov	dword ptr [esp + 0x18], 0x2
 80c490b:      	mov	dword ptr [esp + 0x14], 0x2
 80c4913:      	mov	dword ptr [esp + 0x10], 0xffffffff
 80c491b:      	movzx	eax, byte ptr [esi + 0x4d8]
 80c4922:      	mov	dword ptr [esp + 0xc], eax
 80c4926:      	movzx	eax, byte ptr [esi + 0x4d7]
 80c492d:      	mov	dword ptr [esp + 0x4], 0x8252a20
 80c4935:      	mov	dword ptr [esp + 0x8], eax
 80c4939:      	mov	eax, dword ptr [esi + 0x4c4]
 80c493f:      	mov	dword ptr [esp], eax
 80c4942:      	call	0x80d03b0 <X_ZONE::SendPacketToCompanySubZone(XPACKET*, unsigned char, unsigned char, int, unsigned char, unsigned char)>
 80c4947:      	jmp	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c494c:      	movzx	eax, byte ptr [esi + 0x4cc]
 80c4953:      	mov	dword ptr [esp + 0xc], eax
 80c4957:      	movzx	eax, byte ptr [esi + 0x4cb]
 80c495e:      	mov	dword ptr [esp + 0x8], eax
 80c4962:      	movzx	eax, byte ptr [esi + 0x4b2]
 80c4969:      	mov	dword ptr [esp + 0x4], eax
 80c496d:      	mov	eax, dword ptr [esi + 0x4c4]
 80c4973:      	mov	dword ptr [esp], eax
 80c4976:      	call	0x80bf880 <XMAP::IsInArea(unsigned char, unsigned char, unsigned char)>
 80c497b:      	test	al, al
 80c497d:      	je	0x80c483d <XMOB::ComRandomMove()+0x10d>
 80c4983:      	movzx	eax, byte ptr [ebp - 0xe]
 80c4987:      	mov	dword ptr [esp + 0xc], eax
 80c498b:      	movzx	eax, byte ptr [ebp - 0xd]
 80c498f:      	mov	dword ptr [esp + 0x8], eax
 80c4993:      	movzx	eax, byte ptr [esi + 0x4b2]
 80c499a:      	mov	dword ptr [esp + 0x4], eax
 80c499e:      	mov	eax, dword ptr [esi + 0x4c4]
 80c49a4:      	mov	dword ptr [esp], eax
 80c49a7:      	call	0x80bf880 <XMAP::IsInArea(unsigned char, unsigned char, unsigned char)>
 80c49ac:      	test	al, al
 80c49ae:      	jne	0x80c483d <XMOB::ComRandomMove()+0x10d>
 80c49b4:      	jmp	0x80c4754 <XMOB::ComRandomMove()+0x24>
 80c49b9:      	nop
 80c49ba:      	lea	esi, [esi]

