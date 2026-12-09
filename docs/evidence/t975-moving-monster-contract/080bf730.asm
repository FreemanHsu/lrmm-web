080bf730 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)>:
 80bf730:      	push	ebp
 80bf731:      	mov	ebp, esp
 80bf733:      	mov	ecx, dword ptr [ebp + 0xc]
 80bf736:      	mov	edx, dword ptr [ebp + 0x10]
 80bf739:      	mov	eax, dword ptr [ebp + 0x14]
 80bf73c:      	cmp	ecx, 0xff
 80bf742:      	ja	0x80bf771 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)+0x41>
 80bf744:      	test	edx, edx
 80bf746:      	js	0x80bf771 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)+0x41>
 80bf748:      	cmp	edx, 0xff
 80bf74e:      	jg	0x80bf771 <XMAP::GetBlock(int, int, CREATURE_MOVE_CHECK_TYPE)+0x41>
 80bf750:      	lea	eax, [eax + 2*eax]
 80bf753:      	lea	edx, [edx + 2*edx]
 80bf756:      	lea	edx, [eax + 4*edx]
 80bf759:      	lea	eax, [ecx + 2*ecx]
 80bf75c:      	shl	eax, 0xa
 80bf75f:      	lea	edx, [edx + eax + 0x10]
 80bf763:      	add	edx, dword ptr [ebp + 0x8]
 80bf766:      	pop	ebp
 80bf767:      	movzx	eax, byte ptr [edx]
 80bf76a:      	or	al, byte ptr [edx + 0x1]
 80bf76d:      	movzx	eax, al
 80bf770:      	ret
 80bf771:      	pop	ebp
 80bf772:      	mov	eax, 0x1
 80bf777:      	ret
 80bf778:      	nop
 80bf779:      	lea	esi, [esi + eiz]

