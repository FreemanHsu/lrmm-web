004af7a0 push ebx
004af7a1 push esi
004af7a2 mov esi, ecx
004af7a4 mov eax, dword ptr [esi + 0x60]
004af7a7 xor ebx, ebx
004af7a9 cmp eax, ebx
004af7ab ja 0x4af93c
004af7b1 mov eax, dword ptr [esp + 0xc]
004af7b5 add eax, 0xfffffb63
004af7ba cmp eax, 6
004af7bd push ebp
004af7be push edi
004af7bf ja 0x4af916
