004409a0 mov eax, dword ptr [esp + 4]
004409a4 cmp eax, dword ptr [ecx + 0x6f0c]
004409aa jge 0x4409b5
004409ac mov ecx, dword ptr [ecx + 0x10]
004409af mov eax, dword ptr [ecx + eax*4]
004409b2 ret 4
004409b5 xor eax, eax
004409b7 ret 4
