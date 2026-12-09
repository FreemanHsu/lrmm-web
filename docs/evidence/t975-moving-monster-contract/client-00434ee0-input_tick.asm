00434ee0 sub esp, 8
00434ee3 push ebx
00434ee4 push esi
00434ee5 mov esi, ecx
00434ee7 xor ebx, ebx
00434ee9 inc word ptr [esi + 0x28]
00434eed cmp word ptr [esi + 0x28], 3
00434ef2 mov byte ptr [esi + 0x2c], bl
00434ef5 jb 0x434f17
00434ef7 inc word ptr [esi + 0x2a]
00434efb mov ecx, dword ptr [0x539760]
00434f01 push ebx
00434f02 call 0x459fd0
00434f07 movzx ecx, word ptr [esi + 0x2a]
00434f0b cmp ecx, eax
00434f0d jl 0x434f13
00434f0f mov word ptr [esi + 0x2a], bx
00434f13 mov word ptr [esi + 0x28], bx
00434f17 mov ecx, dword ptr [0x19f32b0]
00434f1d push 0x16d
00434f22 call 0x4409a0
00434f27 cmp byte ptr [eax + 0x119], bl
00434f2d jne 0x43502c
00434f33 mov dword ptr [esi + 0x30], ebx
00434f36 push 0x1d
00434f38 mov ecx, 0x19ece48
00434f3d mov byte ptr [esp + 0x10], bl
00434f41 mov dword ptr [0x19f3288], ebx
00434f47 mov byte ptr [esp + 0xc], bl
00434f4b call 0x44dd60
00434f50 test eax, eax
00434f52 jne 0x434f67
00434f54 push 0x9d
00434f59 mov ecx, 0x19ece48
00434f5e call 0x44dd60
00434f63 test eax, eax
00434f65 je 0x434f74
00434f67 cmp byte ptr [0x19ec160], bl
00434f6d jne 0x434f74
00434f6f mov byte ptr [esp + 8], 1
00434f74 push ebp
00434f75 mov ebp, dword ptr [esp + 0xc]
00434f79 push edi
00434f7a push ebp
00434f7b lea edx, [esp + 0x18]
00434f7f push edx
00434f80 mov ecx, esi
00434f82 call 0x434dd0
00434f87 mov eax, dword ptr [esi + 0x30]
00434f8a cmp eax, ebx
00434f8c je 0x434f93
00434f8e mov dword ptr [0x19f3288], eax
00434f93 mov ecx, dword ptr [0x19f32b0]
00434f99 call 0x440610
00434f9e test eax, eax
00434fa0 jne 0x434faa
00434fa2 cmp byte ptr [0xd25a20], bl
00434fa8 je 0x434fb0
00434faa mov dword ptr [0x19f3288], ebx
00434fb0 mov ecx, esi
00434fb2 call 0x434340
00434fb7 cmp byte ptr [0x19ec160], 1
00434fbe jne 0x434fca
00434fc0 push ebp
00434fc1 mov ecx, esi
00434fc3 call 0x433570
00434fc8 jmp 0x434ff4
00434fca cmp dword ptr [0x19ece80], ebx
00434fd0 je 0x434fde
00434fd2 mov eax, dword ptr [esp + 0x14]
00434fd6 push eax
00434fd7 mov ecx, esi
00434fd9 call 0x434a00
00434fde cmp dword ptr [0x19ece84], ebx
00434fe4 mov ecx, esi
00434fe6 je 0x434fef
00434fe8 call 0x4335c0
00434fed jmp 0x434ff4
00434fef call 0x4337f0
00434ff4 mov ecx, dword ptr [0x19f32b0]
00434ffa or edi, 0xffffffff
00434ffd call 0x440610
00435002 cmp byte ptr [0xd25a20], bl
00435008 je 0x435016
0043500a mov ecx, dword ptr [0x19f32b0]
00435010 push ebx
00435011 call 0x4409a0
00435016 cmp eax, ebx
00435018 je 0x43501c
0043501a mov edi, dword ptr [eax]
0043501c push ebp
0043501d push edi
0043501e mov ecx, esi
00435020 call 0x432dd0
00435025 call 0x432e70
0043502a pop edi
0043502b pop ebp
0043502c pop esi
0043502d pop ebx
0043502e add esp, 8
00435031 ret 
