0041aa50 lea ecx, [esp + 0x18]
0041aa54 mov dword ptr [esp + 0x30], 0xffffffff
0041aa5c call 0x451970
0041aa61 mov ecx, dword ptr [esp + 0x28]
0041aa65 pop edi
0041aa66 pop esi
0041aa67 pop ebp
0041aa68 pop ebx
0041aa69 mov dword ptr fs:[0], ecx
0041aa70 add esp, 0x24
0041aa73 ret 0x18
0041aa76 int3
0041aa77 int3
0041aa78 int3
0041aa79 int3
0041aa7a int3
0041aa7b int3
0041aa7c int3
0041aa7d int3
0041aa7e int3
0041aa7f int3
0041aa80 push -1
0041aa82 push 0x516770
0041aa87 mov eax, dword ptr fs:[0]
0041aa8d push eax
0041aa8e mov dword ptr fs:[0], esp
0041aa95 sub esp, 0x1c
0041aa98 push ebx
0041aa99 push ebp
0041aa9a push edi
0041aa9b mov edi, ecx
0041aa9d lea ecx, [esp + 0x20]
0041aaa1 call 0x451960
0041aaa6 lea ecx, [esp + 0x18]
0041aaaa mov dword ptr [esp + 0x30], 0
0041aab2 call 0x451960
0041aab7 movzx eax, word ptr [esp + 0x38]
0041aabc movzx ecx, word ptr [esp + 0x4c]
0041aac1 mov dword ptr [esp + 0xc], eax
0041aac5 imul eax, eax, 0x32
0041aac8 add eax, ecx
0041aaca mov eax, dword ptr [eax*4 + 0xd2cb8c]
0041aad1 test eax, eax
0041aad3 mov byte ptr [esp + 0x30], 1
0041aad8 jl 0x41afc6
0041aade mov ebx, eax
0041aae0 imul ebx, ebx, 0x278
0041aae6 mov al, byte ptr [ebx + 0x9876a8]
0041aaec test al, al
0041aaee lea ebp, [ebx + 0x9876a8]
0041aaf4 je 0x41afc6
0041aafa mov al, byte ptr [esp + 0x3c]
0041aafe cmp al, 4
0041ab00 push esi
0041ab01 jne 0x41ab7d
0041ab03 lea edx, [esp + 0x44]
0041ab07 push edx
0041ab08 lea eax, [esp + 0x18]
0041ab0c push eax
0041ab0d mov ecx, 0x19ec178
0041ab12 call 0x40d1c0
0041ab17 mov eax, dword ptr [eax]
0041ab19 cmp eax, dword ptr [0x19ec17c]
0041ab1f je 0x41af92
0041ab25 mov esi, dword ptr [eax + 0x10]
0041ab28 cmp byte ptr [esp + 0x48], 1
0041ab2d mov eax, dword ptr [esp + 0x4c]
0041ab31 jne 0x41ab55
0041ab33 movzx ecx, word ptr [esi + 0x130]
0041ab3a movzx edx, ax
0041ab3d sub ecx, edx
0041ab3f test ecx, ecx
0041ab41 jle 0x41ab4c
0041ab43 sub word ptr [esi + 0x130], ax
0041ab4a jmp 0x41ab55
0041ab4c mov word ptr [esi + 0x130], 0
0041ab55 mov cl, byte ptr [ebx + 0x9876cf]
0041ab5b test cl, cl
0041ab5d je 0x41ac25
0041ab63 push 0
0041ab65 push 0
0041ab67 push eax
0041ab68 mov eax, dword ptr [esp + 0x54]
0041ab6c push eax
0041ab6d push 0
0041ab6f push 3
0041ab71 mov ecx, esi
0041ab73 call 0x417a30
0041ab78 jmp 0x41ac25
0041ab7d cmp al, 2
0041ab7f ja 0x41abd5
0041ab81 movzx eax, al
0041ab84 lea esi, [eax + eax*2]
0041ab87 lea ecx, [esp + 0x44]
0041ab8b push ecx
0041ab8c lea edx, [esp + 0x18]
0041ab90 shl esi, 2
0041ab93 push edx
0041ab94 lea ecx, [esi + 0x19ec79c]
0041ab9a call 0x40d1c0
0041ab9f mov eax, dword ptr [eax]
0041aba1 cmp eax, dword ptr [esi + 0x19ec7a0]
0041aba7 je 0x41af92
0041abad mov esi, dword ptr [eax + 0x10]
0041abb0 mov al, byte ptr [ebx + 0x9876cf]
0041abb6 test al, al
0041abb8 je 0x41ac25
0041abba mov eax, dword ptr [esp + 0x4c]
0041abbe mov ecx, dword ptr [esp + 0x48]
0041abc2 push 0
0041abc4 push 0
0041abc6 push eax
0041abc7 push ecx
0041abc8 push 0
0041abca push 2
0041abcc mov ecx, esi
0041abce call 0x417a30
0041abd3 jmp 0x41ac25
0041abd5 cmp al, 3
0041abd7 jne 0x41af92
0041abdd lea edx, [esp + 0x44]
0041abe1 push edx
0041abe2 lea eax, [esp + 0x18]
0041abe6 push eax
0041abe7 mov ecx, 0x19ec148
0041abec call 0x40d150
0041abf1 mov eax, dword ptr [eax]
0041abf3 cmp eax, dword ptr [0x19ec14c]
0041abf9 je 0x41af92
0041abff mov esi, dword ptr [eax + 0x10]
0041ac02 mov al, byte ptr [ebx + 0x9876cf]
0041ac08 test al, al
0041ac0a je 0x41ac25
0041ac0c mov ecx, dword ptr [esp + 0x4c]
0041ac10 mov edx, dword ptr [esp + 0x48]
0041ac14 push 0
0041ac16 push 0
0041ac18 push ecx
0041ac19 push edx
0041ac1a push 0
0041ac1c push 1
0041ac1e mov ecx, esi
0041ac20 call 0x41a690
0041ac25 mov ecx, dword ptr [edi + 0xb4]
0041ac2b mov eax, dword ptr [edi + 0xb0]
0041ac31 lea edx, [esp + 0x14]
0041ac35 mov dword ptr [esp + 0x28], ecx
0041ac39 push edx
0041ac3a mov ecx, esi
0041ac3c mov dword ptr [esp + 0x28], eax
0041ac40 call 0x4504e0
0041ac45 mov ecx, dword ptr [eax]
0041ac47 mov dword ptr [esp + 0x1c], ecx
0041ac4b mov edx, dword ptr [eax + 4]
0041ac4e lea ecx, [esp + 0x14]
0041ac52 mov dword ptr [esp + 0x20], edx
0041ac56 call 0x451970
0041ac5b mov edx, dword ptr [esp + 0x28]
0041ac5f mov eax, dword ptr [esp + 0x20]
0041ac63 mov ecx, dword ptr [esp + 0x1c]
0041ac67 sub eax, edx
0041ac69 mov edx, dword ptr [esp + 0x24]
0041ac6d push eax
0041ac6e sub ecx, edx
0041ac70 push ecx
0041ac71 call 0x4483b0
0041ac76 mov byte ptr [edi + 0x8e], al
0041ac7c mov eax, dword ptr [esp + 0x18]
0041ac80 add eax, -2
0041ac83 add esp, 8
0041ac86 cmp eax, 0x1b
0041ac89 ja 0x41aee7
0041ac8f movzx edx, byte ptr [eax + 0x41b028]
0041ac96 jmp dword ptr [edx*4 + 0x41affc]
