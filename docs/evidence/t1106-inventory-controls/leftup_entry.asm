0048a520 push -1
0048a522 push 0x518f6e
0048a527 mov eax, dword ptr fs:[0]
0048a52d push eax
0048a52e mov eax, 0x2dc0
0048a533 mov dword ptr fs:[0], esp
0048a53a call 0x4f7260
0048a53f mov eax, dword ptr [0x52e43c]
0048a544 xor eax, esp
0048a546 push ebx
0048a547 push esi
0048a548 mov esi, dword ptr [esp + 0x2ddc]
0048a54f mov dword ptr [esp + 0x2dc4], eax
0048a556 call 0x48a4c0
0048a55b mov ecx, dword ptr [0x19f32b0]
0048a561 push 0x467
0048a566 call 0x4409a0
0048a56b mov cl, byte ptr [eax + 0x119]
0048a571 test cl, cl
0048a573 mov ebx, dword ptr [esp + 0x2dd8]
0048a57a je 0x48a588
0048a57c cmp ebx, 0x469
0048a582 jne 0x491c4f
0048a588 mov ecx, dword ptr [0x19f6d70]
0048a58e push ebp
0048a58f xor ebp, ebp
0048a591 cmp ecx, ebp
0048a593 push edi
0048a594 mov edi, dword ptr [esp + 0x2de8]
0048a59b je 0x48a5aa
0048a59d mov eax, dword ptr [ecx]
0048a59f push 0x19ec18c
0048a5a4 push edi
0048a5a5 push esi
0048a5a6 push ebx
0048a5a7 call dword ptr [eax + 8]
0048a5aa mov ecx, dword ptr [0x19f729c]
0048a5b0 cmp ecx, ebp
0048a5b2 je 0x48a5c1
0048a5b4 mov edx, dword ptr [ecx]
0048a5b6 push 0x19ec18c
0048a5bb push edi
0048a5bc push esi
0048a5bd push ebx
0048a5be call dword ptr [edx + 8]
0048a5c1 lea eax, [ebx - 8]
0048a5c4 cmp eax, 0x491
0048a5c9 ja 0x491c3d
0048a5cf movzx eax, byte ptr [eax + 0x492054]
0048a5d6 jmp dword ptr [eax*4 + 0x491c74]
