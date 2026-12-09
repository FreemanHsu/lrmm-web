00451180 push esi
00451181 mov esi, ecx
00451183 mov eax, dword ptr [esi + 0x24]
00451186 test eax, eax
00451188 je 0x45118f
0045118a cmp dword ptr [eax], 0
0045118d jne 0x451195
0045118f xor al, al
00451191 pop esi
00451192 ret 8
00451195 push ebx
00451196 mov ebx, dword ptr [esp + 0x10]
0045119a push ebp
0045119b mov ebp, dword ptr [esp + 0x10]
0045119f push edi
004511a0 xor edi, edi
004511a2 movsx eax, word ptr [esi + 0x3e]
004511a6 movsx ecx, word ptr [esi + 0x40]
004511aa movsx edx, word ptr [esi + 0x46]
004511ae push eax
004511af mov eax, dword ptr [0x8bc6b4]
004511b4 push ecx
004511b5 push edx
004511b6 push edi
004511b7 mov ecx, ebx
004511b9 sub ecx, eax
004511bb push ecx
004511bc mov ecx, dword ptr [0x8bc6b0]
004511c2 mov edx, ebp
004511c4 sub edx, ecx
004511c6 push edx
004511c7 mov edx, dword ptr [esi + 0x34]
004511ca sub edx, eax
004511cc mov eax, dword ptr [esi + 0x30]
004511cf sub eax, ecx
004511d1 mov ecx, dword ptr [esi + 0x24]
004511d4 mov ecx, dword ptr [ecx]
004511d6 push edx
004511d7 push eax
004511d8 call 0x45a570
004511dd cmp al, 1
004511df je 0x4511f0
004511e1 inc edi
004511e2 cmp edi, 8
004511e5 jl 0x4511a2
004511e7 pop edi
004511e8 pop ebp
004511e9 pop ebx
004511ea xor al, al
004511ec pop esi
004511ed ret 8
004511f0 pop edi
004511f1 pop ebp
004511f2 pop ebx
004511f3 mov al, 1
004511f5 pop esi
004511f6 ret 8
