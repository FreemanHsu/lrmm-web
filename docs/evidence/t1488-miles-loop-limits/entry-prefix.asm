
/Users/jun/Documents/lrmm/client-test/猎人mm客户端/mss32.dll:	file format coff-i386

Disassembly of section mnpvuusy:

21337000 <mnpvuusy>:
21337000: 83 ec 04                     	subl	$0x4, %esp
21337003: 50                           	pushl	%eax
21337004: 53                           	pushl	%ebx
21337005: e8 01 00 00 00               	calll	0x2133700b <mnpvuusy+0xb>
2133700a: cc                           	int3
2133700b: 58                           	popl	%eax
2133700c: 89 c3                        	movl	%eax, %ebx
2133700e: 40                           	incl	%eax
2133700f: 2d 00 e0 0c 00               	subl	$0xce000, %eax          # imm = 0xCE000
21337014: 2d 6b a4 09 10               	subl	$0x1009a46b, %eax       # imm = 0x1009A46B
21337019: 05 60 a4 09 10               	addl	$0x1009a460, %eax       # imm = 0x1009A460
2133701e: 80 3b cc                     	cmpb	$-0x34, (%ebx)
21337021: 75 19                        	jne	0x2133703c <mnpvuusy+0x3c>
21337023: c6 03 00                     	movb	$0x0, (%ebx)
21337026: bb 00 10 00 00               	movl	$0x1000, %ebx           # imm = 0x1000
2133702b: 68 15 32 05 59               	pushl	$0x59053215             # imm = 0x59053215
21337030: 68 40 0e b8 68               	pushl	$0x68b80e40             # imm = 0x68B80E40
21337035: 53                           	pushl	%ebx
21337036: 50                           	pushl	%eax
21337037: e8 0a 00 00 00               	calll	0x21337046 <mnpvuusy+0x46>
2133703c: 83 c0 00                     	addl	$0x0, %eax
2133703f: 89 44 24 08                  	movl	%eax, 0x8(%esp)
21337043: 5b                           	popl	%ebx
21337044: 58                           	popl	%eax
21337045: c3                           	retl
21337046: 55                           	pushl	%ebp
21337047: 89 e5                        	movl	%esp, %ebp
21337049: 50                           	pushl	%eax
2133704a: 53                           	pushl	%ebx
2133704b: 51                           	pushl	%ecx
2133704c: 56                           	pushl	%esi
2133704d: 8b 75 08                     	movl	0x8(%ebp), %esi
21337050: 8b 4d 0c                     	movl	0xc(%ebp), %ecx
21337053: c1 e9 02                     	shrl	$0x2, %ecx
21337056: 8b 45 10                     	movl	0x10(%ebp), %eax
21337059: 8b 5d 14                     	movl	0x14(%ebp), %ebx
2133705c: 85 c9                        	testl	%ecx, %ecx
2133705e: 74 0a                        	je	0x2133706a <mnpvuusy+0x6a>
21337060: 31 06                        	xorl	%eax, (%esi)
21337062: 01 1e                        	addl	%ebx, (%esi)
21337064: 83 c6 04                     	addl	$0x4, %esi
21337067: 49                           	decl	%ecx
21337068: eb f2                        	jmp	0x2133705c <mnpvuusy+0x5c>
2133706a: 5e                           	popl	%esi
2133706b: 59                           	popl	%ecx
2133706c: 5b                           	popl	%ebx
2133706d: 58                           	popl	%eax
2133706e: c9                           	leave
2133706f: c2 10 00                     	retl	$0x10
21337072: 5f                           	popl	%edi
21337073: d1 15 0f ce df 35            	rcll	0x35dfce0f
21337079: b2 b6                        	movb	$-0x4a, %dl
2133707b: fd                           	std
2133707c: a5                           	movsl	(%esi), %es:(%edi)
2133707d: 5e                           	popl	%esi
2133707e: 80 7c 34 77 c7               	cmpb	$-0x39, 0x77(%esp,%esi)
