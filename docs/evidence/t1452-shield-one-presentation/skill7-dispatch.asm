0041ade5 push 1
0041ade7 push 0
0041ade9 push 1
0041adeb push esi
0041adec mov ecx, ebp
0041adee push edi
0041adef call 0x437910
0041adf4 cmp word ptr [esp + 0x50], 5
0041adfa jne 0x41aef6
0041ae00 mov ecx, 0x9a0e00
0041ae05 jmp 0x41aee9
0041ae0a cmp byte ptr [esp + 0x5c], 0xe
0041ae0f push 1
0041ae11 push 0
0041ae13 push 1
0041ae15 push esi
0041ae16 push edi
0041ae17 lea ecx, [ebx + 0x987b98]
0041ae1d je 0x41ae21
0041ae1f mov ecx, ebp
0041ae21 call 0x437910
0041ae26 mov dl, byte ptr [esp + 0x40]
0041ae2a cmp dl, byte ptr [esp + 0x54]
0041ae2e jne 0x41aef6
0041ae34 mov ax, word ptr [esp + 0x44]
0041ae39 cmp ax, word ptr [esp + 0x58]
0041ae3e jne 0x41aef6
0041ae44 mov ecx, 0x9a7f90
0041ae49 jmp 0x41aee9
0041ae4e push 1
0041ae50 push 0
0041ae52 push 1
0041ae54 push esi
0041ae55 push edi
0041ae56 mov ecx, ebp
0041ae58 call 0x437910
0041ae5d mov cl, byte ptr [esp + 0x40]
0041ae61 cmp cl, byte ptr [esp + 0x54]
0041ae65 jne 0x41aef6
0041ae6b mov dx, word ptr [esp + 0x44]
0041ae70 cmp dx, word ptr [esp + 0x58]
0041ae75 jne 0x41aef6
0041ae77 mov ecx, 0x9a9ab8
0041ae7c jmp 0x41aee9
0041ae7e push 1
0041ae80 push 0
0041ae82 push 1
0041ae84 push esi
0041ae85 push edi
0041ae86 mov ecx, ebp
0041ae88 call 0x437910
0041ae8d mov al, byte ptr [esp + 0x40]
0041ae91 cmp al, byte ptr [esp + 0x54]
0041ae95 jne 0x41aef6
0041ae97 mov cx, word ptr [esp + 0x44]
0041ae9c cmp cx, word ptr [esp + 0x58]
0041aea1 jne 0x41aef6
0041aea3 mov ecx, 0x9ab368
0041aea8 jmp 0x41aee9
0041aeaa cmp byte ptr [esp + 0x48], 0xe
0041aeaf mov eax, dword ptr [ebx + 0x987714]
0041aeb5 jne 0x41aec8
0041aeb7 cmp eax, 1
0041aeba jne 0x41aee7
0041aebc mov dword ptr [ebx + 0x987714], 0
0041aec6 jmp 0x41aee7
0041aec8 test eax, eax
0041aeca jne 0x41aee7
0041aecc mov dword ptr [ebx + 0x987714], 1
0041aed6 jmp 0x41aee7
0041aed8 push 1
0041aeda push 0
0041aedc push 1
0041aede push esi
0041aedf push edi
0041aee0 mov ecx, ebp
0041aee2 call 0x437910
0041aee7 mov ecx, ebp
0041aee9 push 1
0041aeeb push 0
0041aeed push 1
0041aeef push esi
0041aef0 push edi
0041aef1 call 0x437910
0041aef6 mov bl, byte ptr [esp + 0x48]
0041aefa cmp bl, 0xe
0041aefd jne 0x41af11
0041aeff push 2
0041af01 push 0
0041af03 push 1
0041af05 push esi
0041af06 push edi
0041af07 mov ecx, 0x985850
0041af0c call 0x437910
0041af11 mov edx, dword ptr [edi]
0041af13 push 3
0041af15 mov ecx, edi
0041af17 call dword ptr [edx + 0x28]
0041af1a cmp bl, 1
0041af1d jne 0x41af92
0041af1f mov al, byte ptr [esi + 0x75]
