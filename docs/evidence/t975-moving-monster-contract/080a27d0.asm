080a27d0 <XHERO::ComPathFinder()>:
 80a27d0:      	push	ebp
 80a27d1:      	mov	ebp, esp
 80a27d3:      	push	edi
 80a27d4:      	push	esi
 80a27d5:      	push	ebx
 80a27d6:      	sub	esp, 0x7c
 80a27d9:      	mov	eax, dword ptr [ebp + 0x8]
 80a27dc:      	cmp	byte ptr [eax + 0x1aed4], 0x0
 80a27e3:      	je	0x80a2a80 <XHERO::ComPathFinder()+0x2b0>
 80a27e9:      	cmp	byte ptr [eax + 0x1aee2], 0x0
 80a27f0:      	jne	0x80a2a80 <XHERO::ComPathFinder()+0x2b0>
 80a27f6:      	mov	edx, eax
 80a27f8:      	movzx	eax, word ptr [eax + 0x1aeda]
 80a27ff:      	cmp	ax, word ptr [edx + 0x1e]
 80a2803:      	je	0x80a2a9b <XHERO::ComPathFinder()+0x2cb>
 80a2809:      	mov	ecx, dword ptr [ebp + 0x8]
 80a280c:      	mov	eax, dword ptr [ebp + 0x8]
 80a280f:      	movzx	ecx, byte ptr [ecx + 0x1aeda]
 80a2816:      	mov	dword ptr [ebp - 0x70], ecx
 80a2819:      	movzx	edi, byte ptr [eax + 0x1e]
 80a281d:      	movzx	esi, byte ptr [eax + 0x1aedb]
 80a2824:      	movzx	ebx, byte ptr [eax + 0x1f]
 80a2828:      	mov	dword ptr [esp + 0x8], ecx
 80a282c:      	mov	dword ptr [esp], edi
 80a282f:      	mov	dword ptr [esp + 0xc], esi
 80a2833:      	mov	dword ptr [esp + 0x4], ebx
 80a2837:      	call	0x8090ee0 <xGetTileDistance(int, int, int, int)>
 80a283c:      	movzx	eax, ax
 80a283f:      	mov	dword ptr [ebp - 0x6c], eax
 80a2842:      	sub	eax, 0x1
 80a2845:      	jle	0x80a2867 <XHERO::ComPathFinder()+0x97>
 80a2847:      	mov	edx, esi
 80a2849:      	sub	edx, ebx
 80a284b:      	mov	eax, edx
 80a284d:      	sar	eax, 0x1f
 80a2850:      	xor	edx, eax
 80a2852:      	sub	edx, eax
 80a2854:      	mov	eax, dword ptr [ebp - 0x70]
 80a2857:      	sub	eax, edi
 80a2859:      	mov	ecx, eax
 80a285b:      	sar	ecx, 0x1f
 80a285e:      	xor	eax, ecx
 80a2860:      	sub	eax, ecx
 80a2862:      	add	edx, eax
 80a2864:      	add	dword ptr [ebp - 0x6c], edx
 80a2867:      	mov	dword ptr [ebp - 0x60], 0x0
 80a286e:      	jmp	0x80a28a1 <XHERO::ComPathFinder()+0xd1>
 80a2870:      	mov	edx, dword ptr [ebp - 0x68]
 80a2873:      	sub	edx, ebx
 80a2875:      	mov	eax, edx
 80a2877:      	sar	eax, 0x1f
 80a287a:      	xor	edx, eax
 80a287c:      	sub	edx, eax
 80a287e:      	mov	eax, dword ptr [ebp - 0x64]
 80a2881:      	sub	eax, esi
 80a2883:      	mov	ecx, eax
 80a2885:      	sar	ecx, 0x1f
 80a2888:      	xor	eax, ecx
 80a288a:      	sub	eax, ecx
 80a288c:      	mov	ecx, dword ptr [ebp - 0x60]
 80a288f:      	add	edx, eax
 80a2891:      	add	dword ptr [ebp - 0x60], 0x1
 80a2895:      	add	edx, edi
 80a2897:      	cmp	dword ptr [ebp - 0x60], 0x8
 80a289b:      	mov	dword ptr [ebp + 8*ecx - 0x50], edx
 80a289f:      	je	0x80a2920 <XHERO::ComPathFinder()+0x150>
 80a28a1:      	lea	edx, [ebp - 0x14]
 80a28a4:      	lea	ecx, [ebp - 0x10]
 80a28a7:      	mov	dword ptr [esp + 0x8], edx
 80a28ab:      	mov	dword ptr [esp + 0x4], ecx
 80a28af:      	mov	eax, dword ptr [ebp - 0x60]
 80a28b2:      	mov	dword ptr [esp], eax
 80a28b5:      	call	0x8091020 <xReturnXYAtDirection(int, int*, int*)>
 80a28ba:      	mov	edx, dword ptr [ebp + 0x8]
 80a28bd:      	movzx	ecx, byte ptr [edx + 0x1aeda]
 80a28c4:      	movzx	esi, byte ptr [edx + 0x1e]
 80a28c8:      	movzx	ebx, byte ptr [edx + 0x1f]
 80a28cc:      	add	esi, dword ptr [ebp - 0x10]
 80a28cf:      	mov	dword ptr [ebp - 0x64], ecx
 80a28d2:      	movzx	eax, byte ptr [edx + 0x1aedb]
 80a28d9:      	add	ebx, dword ptr [ebp - 0x14]
 80a28dc:      	mov	dword ptr [ebp - 0x10], esi
 80a28df:      	mov	dword ptr [ebp - 0x14], ebx
 80a28e2:      	mov	dword ptr [ebp - 0x68], eax
 80a28e5:      	mov	dword ptr [esp + 0xc], eax
 80a28e9:      	mov	dword ptr [esp + 0x8], ecx
 80a28ed:      	mov	dword ptr [esp + 0x4], ebx
 80a28f1:      	mov	dword ptr [esp], esi
 80a28f4:      	call	0x8090ee0 <xGetTileDistance(int, int, int, int)>
 80a28f9:      	mov	edx, dword ptr [ebp - 0x60]
 80a28fc:      	mov	dword ptr [ebp + 8*edx - 0x54], edx
 80a2900:      	movzx	edi, ax
 80a2903:      	cmp	edi, 0x1
 80a2906:      	jg	0x80a2870 <XHERO::ComPathFinder()+0xa0>
 80a290c:      	add	dword ptr [ebp - 0x60], 0x1
 80a2910:      	cmp	dword ptr [ebp - 0x60], 0x8
 80a2914:      	mov	dword ptr [ebp + 8*edx - 0x50], edi
 80a2918:      	jne	0x80a28a1 <XHERO::ComPathFinder()+0xd1>
 80a291a:      	lea	esi, [esi]
 80a2920:      	lea	edx, [ebp - 0x54]
 80a2923:      	xor	esi, esi
 80a2925:      	mov	dword ptr [esp + 0x8], 0x7
 80a292d:      	mov	dword ptr [esp + 0x4], 0x0
 80a2935:      	mov	dword ptr [esp], edx
 80a2938:      	call	0x8090f40 <xSortData(XSORTDATA*, int, int)>
 80a293d:      	mov	eax, dword ptr [ebp - 0x54]
 80a2940:      	mov	ecx, dword ptr [ebp + 0x8]
 80a2943:      	mov	byte ptr [ecx + 0x1aed8], al
 80a2949:      	jmp	0x80a29c4 <XHERO::ComPathFinder()+0x1f4>
 80a294b:      	nop
 80a294c:      	lea	esi, [esi + eiz]
 80a2950:      	lea	edx, [ebp - 0x10]
 80a2953:      	lea	eax, [ebp - 0x14]
 80a2956:      	mov	dword ptr [esp + 0x4], edx
 80a295a:      	mov	dword ptr [esp + 0x8], eax
 80a295e:      	mov	eax, dword ptr [ebp + 8*esi - 0x54]
 80a2962:      	mov	dword ptr [esp], eax
 80a2965:      	call	0x8091020 <xReturnXYAtDirection(int, int*, int*)>
 80a296a:      	mov	ecx, dword ptr [ebp + 0x8]
 80a296d:      	movzx	edx, byte ptr [ecx + 0x1e]
 80a2971:      	movzx	eax, byte ptr [ecx + 0x1f]
 80a2975:      	add	eax, dword ptr [ebp - 0x14]
 80a2978:      	add	edx, dword ptr [ebp - 0x10]
 80a297b:      	mov	dword ptr [ebp - 0x14], eax
 80a297e:      	mov	dword ptr [ebp - 0x10], edx
 80a2981:      	mov	dword ptr [esp + 0xc], 0x0
 80a2989:      	mov	dword ptr [esp + 0x8], eax
 80a298d:      	mov	dword ptr [esp + 0x4], edx
 80a2991:      	mov	eax, dword ptr [ecx + 0x1aed0]
 80a2997:      	mov	eax, dword ptr [eax + 0x1da6c]
 80a299d:      	mov	dword ptr [esp], eax
 80a29a0:      	call	0x80bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>
 80a29a5:      	test	al, al
 80a29a7:      	jne	0x80a29b6 <XHERO::ComPathFinder()+0x1e6>
 80a29a9:      	mov	eax, dword ptr [ebp - 0x6c]
 80a29ac:      	cmp	eax, dword ptr [ebp + 8*esi - 0x50]
 80a29b0:      	jg	0x80a2a47 <XHERO::ComPathFinder()+0x277>
 80a29b6:      	lea	ebx, [esi + 0x1]
 80a29b9:      	cmp	ebx, 0x7
 80a29bc:      	jg	0x80a2a88 <XHERO::ComPathFinder()+0x2b8>
 80a29c2:      	mov	esi, ebx
 80a29c4:      	cmp	esi, 0x6
 80a29c7:      	jg	0x80a2950 <XHERO::ComPathFinder()+0x180>
 80a29c9:      	lea	ebx, [esi + 0x1]
 80a29cc:      	mov	eax, dword ptr [ebp + 8*esi - 0x50]
 80a29d0:      	cmp	eax, dword ptr [ebp + 8*ebx - 0x50]
 80a29d4:      	jne	0x80a2950 <XHERO::ComPathFinder()+0x180>
 80a29da:      	test	byte ptr [ebp + 8*esi - 0x54], 0x1
 80a29df:      	jne	0x80a2950 <XHERO::ComPathFinder()+0x180>
 80a29e5:      	lea	edx, [ebp - 0x10]
 80a29e8:      	lea	eax, [ebp - 0x14]
 80a29eb:      	mov	dword ptr [esp + 0x4], edx
 80a29ef:      	mov	dword ptr [esp + 0x8], eax
 80a29f3:      	mov	eax, dword ptr [ebp + 8*ebx - 0x54]
 80a29f7:      	mov	dword ptr [esp], eax
 80a29fa:      	call	0x8091020 <xReturnXYAtDirection(int, int*, int*)>
 80a29ff:      	mov	ecx, dword ptr [ebp + 0x8]
 80a2a02:      	movzx	edx, byte ptr [ecx + 0x1e]
 80a2a06:      	movzx	eax, byte ptr [ecx + 0x1f]
 80a2a0a:      	add	eax, dword ptr [ebp - 0x14]
 80a2a0d:      	add	edx, dword ptr [ebp - 0x10]
 80a2a10:      	mov	dword ptr [ebp - 0x14], eax
 80a2a13:      	mov	dword ptr [ebp - 0x10], edx
 80a2a16:      	mov	dword ptr [esp + 0xc], 0x0
 80a2a1e:      	mov	dword ptr [esp + 0x8], eax
 80a2a22:      	mov	dword ptr [esp + 0x4], edx
 80a2a26:      	mov	eax, dword ptr [ecx + 0x1aed0]
 80a2a2c:      	mov	eax, dword ptr [eax + 0x1da6c]
 80a2a32:      	mov	dword ptr [esp], eax
 80a2a35:      	call	0x80bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>
 80a2a3a:      	test	al, al
 80a2a3c:      	je	0x80a29b9 <XHERO::ComPathFinder()+0x1e9>
 80a2a42:      	jmp	0x80a2950 <XHERO::ComPathFinder()+0x180>
 80a2a47:      	mov	edx, dword ptr [ebp + 8*esi - 0x54]
 80a2a4b:      	cmp	edx, 0x2
 80a2a4e:      	nop
 80a2a50:      	je	0x80a2aab <XHERO::ComPathFinder()+0x2db>
 80a2a52:      	cmp	edx, 0x6
 80a2a55:      	je	0x80a2aab <XHERO::ComPathFinder()+0x2db>
 80a2a57:      	mov	eax, dword ptr [ebp + 0x8]
 80a2a5a:      	mov	byte ptr [eax + 0x1aee1], 0x20
 80a2a61:      	mov	eax, dword ptr [ebp - 0x10]
 80a2a64:      	mov	ecx, dword ptr [ebp + 0x8]
 80a2a67:      	mov	byte ptr [ecx + 0x1aede], al
 80a2a6d:      	mov	eax, dword ptr [ebp - 0x14]
 80a2a70:      	mov	byte ptr [ecx + 0x1aed8], dl
 80a2a76:      	mov	byte ptr [ecx + 0x1aedf], al
 80a2a7c:      	lea	esi, [esi + eiz]
 80a2a80:      	add	esp, 0x7c
 80a2a83:      	pop	ebx
 80a2a84:      	pop	esi
 80a2a85:      	pop	edi
 80a2a86:      	pop	ebp
 80a2a87:      	ret
 80a2a88:      	mov	eax, dword ptr [ebp + 0x8]
 80a2a8b:      	mov	dword ptr [esp], eax
 80a2a8e:      	call	0x80a2120 <XHERO::Stop()>
 80a2a93:      	add	esp, 0x7c
 80a2a96:      	pop	ebx
 80a2a97:      	pop	esi
 80a2a98:      	pop	edi
 80a2a99:      	pop	ebp
 80a2a9a:      	ret
 80a2a9b:      	mov	dword ptr [esp], edx
 80a2a9e:      	call	0x80a2120 <XHERO::Stop()>
 80a2aa3:      	add	esp, 0x7c
 80a2aa6:      	pop	ebx
 80a2aa7:      	pop	esi
 80a2aa8:      	pop	edi
 80a2aa9:      	pop	ebp
 80a2aaa:      	ret
 80a2aab:      	mov	ecx, dword ptr [ebp + 0x8]
 80a2aae:      	mov	byte ptr [ecx + 0x1aee1], 0x40
 80a2ab5:      	jmp	0x80a2a61 <XHERO::ComPathFinder()+0x291>
 80a2ab7:      	nop
 80a2ab8:      	nop
 80a2ab9:      	lea	esi, [esi + eiz]

