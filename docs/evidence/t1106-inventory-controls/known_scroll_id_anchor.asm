0048b75b mov ecx, dword ptr [0x19f32b0]
0048b761 push 0x9f
0048b766 call 0x4409a0
0048b76b cmp eax, ebp
0048b76d je 0x491c3d
0048b773 mov ecx, dword ptr [0x19f32b0]
0048b779 mov esi, dword ptr [eax + 0x114]
0048b77f push 0xaf
0048b784 call 0x4409a0
0048b789 cmp eax, ebp
0048b78b je 0x491c3d
0048b791 mov ecx, dword ptr [eax + 0x10c]
0048b797 mov ebx, dword ptr [eax + 0x104]
0048b79d mov edi, dword ptr [0x19f32a8]
0048b7a3 sub edi, ecx
0048b7a5 mov ecx, dword ptr [eax + 0x114]
0048b7ab sub ecx, esi
0048b7ad mov eax, 0x2aaaaaab
0048b7b2 imul ecx
0048b7b4 sar edx, 1
0048b7b6 mov ecx, edx
0048b7b8 sub edi, ebx
0048b7ba shr ecx, 0x1f
0048b7bd add ecx, edx
0048b7bf mov eax, edi
0048b7c1 cdq 
0048b7c2 idiv ecx
0048b7c4 cmp eax, ebp
0048b7c6 jl 0x491c3d
0048b7cc cmp eax, 0xc
0048b7cf jg 0x491c3d
0048b7d5 mov dword ptr [0x19f72b4], eax
0048b7da jmp 0x491c3d
0048b7df mov eax, dword ptr [0x19f72b4]
0048b7e4 cmp eax, ebp
0048b7e6 jle 0x48b7ee
0048b7e8 dec eax
0048b7e9 mov dword ptr [0x19f72b4], eax
0048b7ee push ebp
0048b7ef push 0x9d
0048b7f4 call 0x481bd0
0048b7f9 add esp, 8
0048b7fc jmp 0x491c3d
0048b801 mov eax, dword ptr [0x19f72b4]
0048b806 cmp eax, 0xc
0048b809 jge 0x48b811
0048b80b inc eax
0048b80c mov dword ptr [0x19f72b4], eax
0048b811 push ebp
0048b812 push 0x9e
0048b817 call 0x481bd0
0048b81c add esp, 8
0048b81f jmp 0x491c3d
