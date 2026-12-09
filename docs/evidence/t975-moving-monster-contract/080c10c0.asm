080c10c0 <XMOB::chkPrecondSkillToBeApplied()>:
 80c10c0:      	push	ebp
 80c10c1:      	mov	ebp, esp
 80c10c3:      	mov	eax, dword ptr [ebp + 0x8]
 80c10c6:      	cmp	byte ptr [eax + 0x4], 0x0
 80c10ca:      	je	0x80c10f2 <XMOB::chkPrecondSkillToBeApplied()+0x32>
 80c10cc:      	cmp	byte ptr [eax + 0x2e], 0x1
 80c10d0:      	je	0x80c10f2 <XMOB::chkPrecondSkillToBeApplied()+0x32>
 80c10d2:      	movzx	eax, word ptr [eax + 0x12]
 80c10d6:      	pop	ebp
 80c10d7:      	imul	eax, eax, 0x98
 80c10dd:      	movzx	eax, byte ptr [eax + 0x825cffc]
 80c10e4:      	and	eax, -0x80
 80c10e7:      	cmp	al, 0x1
 80c10e9:      	sbb	eax, eax
 80c10eb:      	and	eax, -0x4
 80c10ee:      	add	eax, 0x5
 80c10f1:      	ret
 80c10f2:      	pop	ebp
 80c10f3:      	mov	eax, 0x7
 80c10f8:      	ret
 80c10f9:      	nop
 80c10fa:      	lea	esi, [esi]

