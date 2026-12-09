0041cbc0 push -1
0041cbc2 push 0x51691b
0041cbc7 mov eax, dword ptr fs:[0]
0041cbcd push eax
0041cbce mov eax, 0x15f0
0041cbd3 mov dword ptr fs:[0], esp
0041cbda call 0x4f7260
0041cbdf mov eax, dword ptr [0x52e43c]
0041cbe4 xor eax, esp
0041cbe6 mov dword ptr [esp + 0x15ec], eax
0041cbed cmp byte ptr [0x8919d8], 2
0041cbf4 push esi
0041cbf5 mov esi, dword ptr [esp + 0x1608]
0041cbfc push edi
0041cbfd mov edi, ecx
0041cbff jne 0x41cc2a
0041cc01 push 0xff000000
0041cc06 push 0xffffff20
0041cc0b push 0xbf
0041cc10 push 1
0041cc12 call 0x42f190
0041cc17 add esp, 8
0041cc1a push eax
0041cc1b mov ecx, 0x5d40d0
0041cc20 call 0x432880
0041cc25 jmp 0x41cd0e
0041cc2a lea ecx, [esp + 0xc]
0041cc2e call 0x451530
0041cc33 push 0x98
0041cc38 lea ecx, [esp + 0x10]
0041cc3c mov dword ptr [esp + 0x1604], 0
0041cc47 call 0x4515c0
0041cc4c push 3
0041cc4e lea ecx, [esp + 0x10]
0041cc52 call 0x4515c0
0041cc57 mov eax, dword ptr [esp + 0x1608]
0041cc5e push eax
0041cc5f lea ecx, [esp + 0x10]
0041cc63 call 0x4515c0
0041cc68 mov eax, dword ptr [esi + 0x2c]
0041cc6b push eax
0041cc6c lea ecx, [esp + 0x10]
0041cc70 call 0x4515c0
0041cc75 mov eax, dword ptr [esi + 0x28]
0041cc78 push eax
0041cc79 lea ecx, [esp + 0x10]
0041cc7d call 0x4515e0
0041cc82 lea ecx, [edi + 0x5668]
0041cc88 cmp esi, ecx
0041cc8a je 0x41ccc5
0041cc8c lea edx, [edi + 0x5860]
0041cc92 cmp esi, edx
0041cc94 je 0x41ccc5
0041cc96 lea eax, [edi + 0x5a58]
0041cc9c cmp esi, eax
0041cc9e je 0x41ccc5
0041cca0 cmp esi, edi
0041cca2 je 0x41ccc5
0041cca4 mov eax, dword ptr [esi + 0xd8]
0041ccaa push eax
0041ccab lea ecx, [esp + 0x10]
0041ccaf call 0x451600
0041ccb4 mov cl, byte ptr [esi + 0xdc]
0041ccba mov byte ptr [esp + 8], cl
0041ccbe mov edx, dword ptr [esp + 8]
0041ccc2 push edx
0041ccc3 jmp 0x41cce4
0041ccc5 mov eax, dword ptr [edi + 0xd8]
0041cccb push eax
0041cccc lea ecx, [esp + 0x10]
0041ccd0 call 0x451600
0041ccd5 mov al, byte ptr [edi + 0xdc]
0041ccdb mov byte ptr [esp + 8], al
0041ccdf mov ecx, dword ptr [esp + 8]
0041cce3 push ecx
0041cce4 lea ecx, [esp + 0x10]
0041cce8 call 0x4515c0
0041cced lea edx, [esp + 0xc]
0041ccf1 push edx
0041ccf2 call 0x4141e0
0041ccf7 add esp, 4
0041ccfa lea ecx, [esp + 0xc]
0041ccfe mov dword ptr [esp + 0x1600], 0xffffffff
0041cd09 call 0x451910
0041cd0e mov ecx, dword ptr [esp + 0x15f8]
0041cd15 pop edi
0041cd16 mov dword ptr fs:[0], ecx
0041cd1d mov ecx, dword ptr [esp + 0x15f0]
0041cd24 pop esi
0041cd25 xor ecx, esp
0041cd27 call 0x4f724b
0041cd2c add esp, 0x15fc
0041cd32 ret 8
