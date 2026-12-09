00443074 lea eax, [esi*4]
0044307b push eax
0044307c mov dword ptr [ebx + 0x6f0c], esi
00443082 call 0x4f9e40
00443087 mov ecx, dword ptr [ebx + 0x6f0c]
0044308d shl ecx, 2
00443090 mov edx, ecx
00443092 shr ecx, 2
00443095 mov edi, eax
00443097 xor eax, eax
00443099 mov dword ptr [ebx + 0x10], edi
0044309c rep stosd dword ptr es:[edi], eax
0044309e mov ecx, edx
004430a0 and ecx, 3
004430a3 rep stosb byte ptr es:[edi], al
004430a5 mov eax, dword ptr [ebx + 0x6eac]
004430ab xor ecx, ecx
004430ad add esp, 4
004430b0 xor edi, edi
004430b2 cmp eax, ecx
004430b4 mov dword ptr [esp + 0x14], ecx
004430b8 jle 0x443178
004430be xor esi, esi
004430c0 mov eax, dword ptr [ebx + 0xc]
004430c3 mov ecx, dword ptr [ebx + 0x10]
004430c6 add eax, esi
004430c8 mov dword ptr [ecx + edi*4], eax
004430cb mov cl, byte ptr [eax + 0x119]
004430d1 inc edi
004430d2 cmp cl, 1
004430d5 mov dword ptr [esp + 0x24], eax
004430d9 jne 0x443113
004430db mov eax, dword ptr [ebx + 0x1c]
004430de mov ecx, dword ptr [eax + 4]
004430e1 lea ebp, [ebx + 0x18]
004430e4 lea edx, [esp + 0x24]
004430e8 push edx
004430e9 push ecx
004430ea push eax
004430eb mov ecx, ebp
004430ed mov dword ptr [esp + 0x2c], eax
004430f1 call 0x441fb0
004430f6 push 1
004430f8 mov ecx, ebp
004430fa mov dword ptr [esp + 0x28], eax
004430fe call 0x442a70
00443103 mov eax, dword ptr [esp + 0x24]
00443107 mov edx, dword ptr [esp + 0x20]
0044310b mov dword ptr [edx + 4], eax
0044310e mov ecx, dword ptr [eax + 4]
00443111 mov dword ptr [ecx], eax
00443113 mov edx, dword ptr [ebx + 0xc]
00443116 mov eax, dword ptr [esi + edx + 0x120]
0044311d test eax, eax
0044311f je 0x443159
00443121 xor ecx, ecx
00443123 test eax, eax
00443125 jle 0x443159
00443127 xor edx, edx
00443129 lea esp, [esp]
00443130 mov eax, dword ptr [ebx + 0xc]
00443133 mov eax, dword ptr [esi + eax + 0x11c]
0044313a mov ebp, dword ptr [ebx + 0x10]
0044313d add eax, edx
0044313f mov dword ptr [ebp + edi*4], eax
00443143 mov eax, dword ptr [ebx + 0xc]
00443146 mov ebp, dword ptr [esi + eax + 0x120]
0044314d inc edi
0044314e inc ecx
0044314f add edx, 0x1bc
00443155 cmp ecx, ebp
00443157 jl 0x443130
00443159 mov eax, dword ptr [esp + 0x14]
0044315d mov ecx, dword ptr [ebx + 0x6eac]
00443163 inc eax
00443164 add esi, 0x1bc
0044316a cmp eax, ecx
0044316c mov dword ptr [esp + 0x14], eax
00443170 jl 0x4430c0
00443176 xor ecx, ecx
