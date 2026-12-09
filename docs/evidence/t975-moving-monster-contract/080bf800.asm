080bf800 <XMAP::SetAttribute(unsigned char, unsigned char, short)>:
 80bf800:      	push	ebp
 80bf801:      	mov	ebp, esp
 80bf803:      	movzx	edx, byte ptr [ebp + 0xc]
 80bf807:      	movzx	eax, byte ptr [ebp + 0x10]
 80bf80b:      	lea	edx, [edx + 2*edx]
 80bf80e:      	lea	eax, [eax + 2*eax]
 80bf811:      	shl	edx, 0xa
 80bf814:      	lea	edx, [edx + 4*eax + 0x10]
 80bf818:      	movsx	eax, word ptr [ebp + 0x14]
 80bf81c:      	add	edx, dword ptr [ebp + 0x8]
 80bf81f:      	cmp	ax, 0x64
 80bf823:      	mov	word ptr [edx + 0xa], ax
 80bf827:      	jle	0x80bf82d <XMAP::SetAttribute(unsigned char, unsigned char, short)+0x2d>
 80bf829:      	add	byte ptr [edx + 0x6], 0x1
 80bf82d:      	pop	ebp
 80bf82e:      	ret
 80bf82f:      	nop

