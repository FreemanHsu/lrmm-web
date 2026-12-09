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
