00486920 push -1
00486922 push 0x518c08
00486927 mov eax, dword ptr fs:[0]
0048692d push eax
0048692e mov eax, 0x2e14
00486933 mov dword ptr fs:[0], esp
0048693a call 0x4f7260
0048693f mov eax, dword ptr [0x52e43c]
00486944 xor eax, esp
00486946 push ebx
00486947 push ebp
00486948 push esi
00486949 mov esi, dword ptr [esp + 0x2e34]
00486950 push edi
00486951 mov dword ptr [esp + 0x2e20], eax
00486958 mov byte ptr [esp + 0x2c58], 0
00486960 xor eax, eax
00486962 mov ecx, 0x3f
00486967 lea edi, [esp + 0x2c59]
0048696e rep stosd dword ptr es:[edi], eax
00486970 mov ecx, dword ptr [0x19f32b0]
00486976 stosw word ptr es:[edi], ax
00486978 push 0x467
0048697d xor ebp, ebp
0048697f stosb byte ptr es:[edi], al
00486980 call 0x4409a0
00486985 mov cl, byte ptr [eax + 0x119]
0048698b test cl, cl
0048698d mov ebx, dword ptr [esp + 0x2e34]
00486994 je 0x4869a2
00486996 cmp ebx, 0x469
0048699c jne 0x489bf0
004869a2 mov ecx, dword ptr [0x19f6d70]
004869a8 cmp ecx, ebp
004869aa mov edi, dword ptr [esp + 0x2e3c]
004869b1 je 0x4869bb
004869b3 mov eax, dword ptr [ecx]
004869b5 push edi
004869b6 push esi
004869b7 push ebx
004869b8 call dword ptr [eax + 4]
004869bb mov ecx, dword ptr [0x19f729c]
004869c1 cmp ecx, ebp
004869c3 je 0x4869cd
004869c5 mov edx, dword ptr [ecx]
004869c7 push edi
004869c8 push esi
004869c9 push ebx
004869ca call dword ptr [edx + 4]
004869cd cmp ebx, 0x234
004869d3 jg 0x488262
004869d9 je 0x488226
004869df cmp ebx, 0x154
004869e5 jg 0x487af4
004869eb je 0x487ae8
004869f1 cmp ebx, 0xb1
004869f7 jg 0x4876f3
004869fd je 0x48748f
00486a03 lea eax, [ebx - 0xc]
00486a06 cmp eax, 0xa2
00486a0b ja 0x489bf0
00486a11 movzx eax, byte ptr [eax + 0x489c8c]
00486a18 jmp dword ptr [eax*4 + 0x489c18]
