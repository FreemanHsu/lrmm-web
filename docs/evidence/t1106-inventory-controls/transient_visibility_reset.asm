0048a4c0 push ecx
0048a4c1 push ebx
0048a4c2 push esi
0048a4c3 xor ebx, ebx
0048a4c5 mov byte ptr [esp + 0xb], 1
0048a4ca xor esi, esi
0048a4cc lea esp, [esp]
0048a4d0 mov ecx, dword ptr [0x1a196fc]
0048a4d6 cmp ecx, ebx
0048a4d8 je 0x48a50b
0048a4da mov eax, dword ptr [0x1a19700]
0048a4df sub eax, ecx
0048a4e1 sar eax, 2
0048a4e4 cmp eax, esi
0048a4e6 jbe 0x48a50b
0048a4e8 mov eax, dword ptr [ecx + esi*4]
0048a4eb mov ecx, dword ptr [0x19f32b0]
0048a4f1 push eax
0048a4f2 call 0x4409a0
0048a4f7 cmp eax, ebx
0048a4f9 je 0x48a504
0048a4fb mov byte ptr [eax + 0x119], bl
0048a501 inc esi
0048a502 jmp 0x48a4d0
0048a504 mov byte ptr [esp + 0xb], bl
0048a508 inc esi
0048a509 jmp 0x48a4d0
0048a50b mov al, byte ptr [esp + 0xb]
0048a50f pop esi
0048a510 pop ebx
0048a511 pop ecx
0048a512 ret 
