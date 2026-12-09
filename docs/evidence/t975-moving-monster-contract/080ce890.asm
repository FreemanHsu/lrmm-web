080ce890 <MakeMovingMobPacket(XPACKET*, XMOB*)>:
 80ce890:      	push	ebp
 80ce891:      	mov	ebp, esp
 80ce893:      	push	edi
 80ce894:      	push	esi
 80ce895:      	push	ebx
 80ce896:      	sub	esp, 0x3c
 80ce899:      	mov	ebx, dword ptr [ebp + 0xc]
 80ce89c:      	movzx	eax, byte ptr [ebx + 0x4cc]
 80ce8a3:      	movzx	edi, byte ptr [ebx + 0x2e]
 80ce8a7:      	movzx	esi, byte ptr [ebx + 0x4cb]
 80ce8ae:      	movzx	ecx, byte ptr [ebx + 0x4d4]
 80ce8b5:      	mov	dword ptr [ebp - 0x30], eax
 80ce8b8:      	movzx	eax, byte ptr [ebx + 0x4cd]
 80ce8bf:      	movzx	edx, word ptr [ebx + 0x12]
 80ce8c3:      	movzx	cx, cl
 80ce8c7:      	mov	dword ptr [ebp - 0x34], eax
 80ce8ca:      	movzx	eax, byte ptr [ebx + 0x4ce]
 80ce8d1:      	shl	edx, 0x5
 80ce8d4:      	or	edx, ecx
 80ce8d6:      	mov	dword ptr [ebp - 0x38], eax
 80ce8d9:      	movzx	eax, word ptr [ebx + 0x32]
 80ce8dd:      	mov	dword ptr [ebp - 0x3c], eax
 80ce8e0:      	movzx	eax, word ptr [ebx]
 80ce8e3:      	mov	word ptr [ebp - 0x1e], dx
 80ce8e7:      	or	ax, 0x8000
 80ce8eb:      	mov	word ptr [ebp - 0x20], ax
 80ce8ef:      	mov	eax, edi
 80ce8f1:      	mov	byte ptr [ebp - 0x1c], al
 80ce8f4:      	mov	eax, esi
 80ce8f6:      	mov	byte ptr [ebp - 0x1b], al
 80ce8f9:      	movzx	eax, byte ptr [ebp - 0x30]
 80ce8fd:      	mov	byte ptr [ebp - 0x1a], al
 80ce900:      	movzx	eax, byte ptr [ebp - 0x34]
 80ce904:      	mov	byte ptr [ebp - 0x19], al
 80ce907:      	movzx	eax, byte ptr [ebp - 0x38]
 80ce90b:      	mov	byte ptr [ebp - 0x18], al
 80ce90e:      	mov	eax, dword ptr [ebx + 0x4e0]
 80ce914:      	mov	dword ptr [ebp - 0x17], eax
 80ce917:      	movzx	eax, word ptr [ebp - 0x3c]
 80ce91b:      	mov	word ptr [ebp - 0x13], ax
 80ce91f:      	mov	dword ptr [ebp - 0x11], 0x0
 80ce926:      	mov	eax, dword ptr [ebp + 0x8]
 80ce929:      	mov	byte ptr [ebp - 0xd], 0x0
 80ce92d:      	mov	dword ptr [esp], eax
 80ce930:      	call	0x80cc790 <XPACKET::Clean()>
 80ce935:      	mov	eax, dword ptr [ebp + 0x8]
 80ce938:      	mov	dword ptr [esp + 0x4], 0x6c
 80ce940:      	mov	dword ptr [esp], eax
 80ce943:      	call	0x80cc7d0 <XPACKET::AddByte(unsigned char)>
 80ce948:      	lea	eax, [ebp - 0x20]
 80ce94b:      	mov	dword ptr [esp + 0x4], eax
 80ce94f:      	mov	eax, dword ptr [ebp + 0x8]
 80ce952:      	mov	dword ptr [esp + 0x8], 0x14
 80ce95a:      	mov	dword ptr [esp], eax
 80ce95d:      	call	0x80cd3b0 <XPACKET::AddStruct(void*, unsigned short)>
 80ce962:      	movzx	eax, word ptr [ebx + 0x76]
 80ce966:      	mov	dword ptr [esp + 0x4], eax
 80ce96a:      	mov	eax, dword ptr [ebp + 0x8]
 80ce96d:      	mov	dword ptr [esp], eax
 80ce970:      	call	0x80cd460 <XPACKET::AddWord(unsigned short)>
 80ce975:      	movzx	eax, word ptr [ebx + 0x7a]
 80ce979:      	mov	dword ptr [esp + 0x4], eax
 80ce97d:      	mov	eax, dword ptr [ebp + 0x8]
 80ce980:      	mov	dword ptr [esp], eax
 80ce983:      	call	0x80cd460 <XPACKET::AddWord(unsigned short)>
 80ce988:      	movzx	eax, byte ptr [ebx + 0xac]
 80ce98f:      	mov	dword ptr [esp + 0x4], eax
 80ce993:      	mov	eax, dword ptr [ebp + 0x8]
 80ce996:      	mov	dword ptr [esp], eax
 80ce999:      	call	0x80cc7d0 <XPACKET::AddByte(unsigned char)>
 80ce99e:      	add	esp, 0x3c
 80ce9a1:      	pop	ebx
 80ce9a2:      	pop	esi
 80ce9a3:      	pop	edi
 80ce9a4:      	pop	ebp
 80ce9a5:      	ret
 80ce9a6:      	lea	esi, [esi]
 80ce9a9:      	lea	edi, [edi + eiz]

