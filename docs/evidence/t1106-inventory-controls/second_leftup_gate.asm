004aebf0 push ebx
004aebf1 push esi
004aebf2 mov esi, ecx
004aebf4 mov eax, dword ptr [esi + 0x60]
004aebf7 xor ebx, ebx
004aebf9 cmp eax, ebx
004aebfb ja 0x4aed7a
004aec01 mov eax, dword ptr [esp + 0xc]
004aec05 add eax, 0xfffffb57
004aec0a cmp eax, 4
004aec0d push ebp
004aec0e push edi
004aec0f ja 0x4aed54
