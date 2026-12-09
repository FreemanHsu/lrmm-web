
# bulk-submit 0x48c934..0x48ca03
0048c934 push ebp
0048c935 push 0x179
0048c93a call 0x481bd0
0048c93f add esp, 8
0048c942 xor ebx, ebx
0048c944 xor edi, edi
0048c946 mov esi, 0x8974c8
0048c94b jmp 0x48c950
0048c94d lea ecx, [ecx]
0048c950 mov al, byte ptr [esi - 0xec]
0048c956 test al, al
0048c958 je 0x48c971
0048c95a cmp byte ptr [esi], 1
0048c95d jne 0x48c971
0048c95f lea ecx, [esi - 0x108]
0048c965 push ecx
0048c966 call 0x481e00
0048c96b add esp, 4
0048c96e add ebx, eax
0048c970 inc edi
0048c971 add esi, 0x1f8
0048c977 cmp esi, 0x899c28
0048c97d jl 0x48c950
0048c97f cmp edi, ebp
0048c981 je 0x491c3d
0048c987 cmp ebx, dword ptr [0x891a30]
0048c98d jbe 0x48c9a0
0048c98f push 0xff000000
0048c994 push 0xffffff20
0048c999 push 0x1e
0048c99b jmp 0x48df96
0048c9a0 lea ecx, [esp + 0xec]
0048c9a7 call 0x451530
0048c9ac push 0xc7
0048c9b1 lea ecx, [esp + 0xf0]
0048c9b8 mov dword ptr [esp + 0x2ddc], 0x12
0048c9c3 call 0x4515c0
0048c9c8 xor edx, edx
0048c9ca mov dl, byte ptr [0x19f72a0]
0048c9d0 lea ecx, [esp + 0xec]
0048c9d7 push edx
0048c9d8 call 0x4515c0
0048c9dd xor eax, eax
0048c9df mov al, byte ptr [0x52d540]
0048c9e4 push eax
0048c9e5 lea ecx, [esp + 0xf0]
0048c9ec call 0x4515c0
0048c9f1 lea ecx, [esp + 0xec]
0048c9f8 push ecx
0048c9f9 call 0x4141e0
0048c9fe jmp 0x48ddf6

# base-cost 0x481e00..0x481e23
00481e00 mov eax, dword ptr [esp + 4]
00481e04 movzx ecx, word ptr [eax + 0x146]
00481e0b mov dword ptr [esp + 4], ecx
00481e0f fild dword ptr [esp + 4]
00481e13 fld qword ptr [0x51d5e8]
00481e19 call 0x4fa4f0
00481e1e jmp 0x4f878c

# client-unclosed-math-dispatch 0x4fa4f0..0x4fa54e
004fa4f0 cmp dword ptr [0x1a25b64], 0
004fa4f7 je 0x4fa52b
004fa4f9 sub esp, 8
004fa4fc stmxcsr dword ptr [esp + 4]
004fa501 mov eax, dword ptr [esp + 4]
004fa505 and eax, 0x1f80
004fa50a cmp eax, 0x1f80
004fa50f jne 0x4fa520
004fa511 fnstcw word ptr [esp]
004fa514 mov ax, word ptr [esp]
004fa518 and ax, 0x7f
004fa51c cmp ax, 0x7f
004fa520 lea esp, [esp + 8]
004fa524 jne 0x4fa52b
004fa526 jmp 0x501a40
004fa52b sub esp, 0x14
004fa52e fxch st(1)
004fa530 fstp qword ptr [esp]
004fa533 fst qword ptr [esp + 8]
004fa537 mov eax, dword ptr [esp + 0xc]
004fa53b call 0x4fa54d
004fa540 add esp, 0x14
004fa543 ret 
004fa544 lea edx, [esp + 0xc]
004fa548 call 0x5017d5
004fa54d mov ecx, eax
