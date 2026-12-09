0045a570 push ecx
0045a571 push ebx
0045a572 lea eax, [esp + 7]
0045a576 push eax
0045a577 mov eax, dword ptr [esp + 0x20]
0045a57b lea edx, [esp + 0xa]
0045a57f push edx
0045a580 mov edx, dword ptr [esp + 0x30]
0045a584 push eax
0045a585 mov eax, dword ptr [esp + 0x30]
0045a589 push edx
0045a58a mov edx, dword ptr [esp + 0x30]
0045a58e push eax
0045a58f xor ebx, ebx
0045a591 push edx
0045a592 mov byte ptr [esp + 0x1e], bl
0045a596 mov byte ptr [esp + 0x1f], bl
0045a59a call 0x45a3e0
0045a59f cmp eax, ebx
0045a5a1 je 0x45a5aa
0045a5a3 cmp byte ptr [esp + 7], 1
0045a5a8 jne 0x45a5b1
0045a5aa xor al, al
0045a5ac pop ebx
0045a5ad pop ecx
0045a5ae ret 0x20
0045a5b1 mov dl, byte ptr [esp + 6]
0045a5b5 cmp dl, 1
0045a5b8 push edi
0045a5b9 jne 0x45a5c6
0045a5bb movsx ecx, word ptr [eax]
0045a5be mov edi, dword ptr [esp + 0x10]
0045a5c2 sub edi, ecx
0045a5c4 jmp 0x45a5cd
0045a5c6 movsx edi, word ptr [eax]
0045a5c9 add edi, dword ptr [esp + 0x10]
0045a5cd movsx ecx, word ptr [eax + 2]
0045a5d1 push ebp
0045a5d2 add ecx, dword ptr [esp + 0x18]
0045a5d6 cmp dl, 1
0045a5d9 mov ebp, dword ptr [esp + 0x1c]
0045a5dd push esi
0045a5de jne 0x45a60c
0045a5e0 cmp edi, ebp
0045a5e2 jl 0x45a602
0045a5e4 movsx edx, word ptr [eax + 4]
0045a5e8 mov esi, edi
0045a5ea sub esi, edx
0045a5ec cmp esi, ebp
0045a5ee jg 0x45a602
0045a5f0 mov edx, dword ptr [esp + 0x24]
0045a5f4 cmp ecx, edx
0045a5f6 jg 0x45a602
0045a5f8 movsx esi, word ptr [eax + 6]
0045a5fc add esi, ecx
0045a5fe cmp esi, edx
0045a600 jge 0x45a62c
0045a602 pop esi
0045a603 pop ebp
0045a604 pop edi
0045a605 xor al, al
0045a607 pop ebx
0045a608 pop ecx
0045a609 ret 0x20
0045a60c cmp edi, ebp
0045a60e jg 0x45a602
0045a610 movsx edx, word ptr [eax + 4]
0045a614 add edx, edi
0045a616 cmp edx, ebp
0045a618 jl 0x45a602
0045a61a mov edx, dword ptr [esp + 0x24]
0045a61e cmp ecx, edx
0045a620 jg 0x45a602
0045a622 movsx esi, word ptr [eax + 6]
0045a626 add esi, ecx
0045a628 cmp esi, edx
0045a62a jl 0x45a602
0045a62c mov edx, dword ptr [eax + 8]
0045a62f mov dword ptr [esp + 0x18], ebx
0045a633 movzx ebx, word ptr [edx]
0045a636 xor eax, eax
0045a638 test ebx, ebx
0045a63a mov dword ptr [esp + 0x20], edx
0045a63e mov esi, 1
0045a643 mov dword ptr [esp + 0x28], ebx
0045a647 jle 0x45a602
0045a649 mov ebx, ecx
0045a64b jmp 0x45a650
0045a64d lea ecx, [ecx]
0045a650 movzx ecx, word ptr [edx + esi*2]
0045a654 movzx edx, word ptr [edx + esi*2 + 2]
0045a659 shl ecx, 0x10
0045a65c or ecx, edx
0045a65e cmp dword ptr [esp + 0x24], ebx
0045a662 jne 0x45a694
0045a664 mov dl, byte ptr [esp + 0x12]
0045a668 test dl, dl
0045a66a jne 0x45a67e
0045a66c lea edx, [eax + edi]
0045a66f cmp edx, ebp
0045a671 jg 0x45a694
0045a673 lea edx, [ecx + eax]
0045a676 add edx, edi
0045a678 cmp edx, ebp
0045a67a jge 0x45a602
0045a67c jmp 0x45a694
0045a67e mov edx, edi
0045a680 sub edx, eax
0045a682 cmp edx, ebp
0045a684 jl 0x45a694
0045a686 mov edx, edi
0045a688 sub edx, ecx
0045a68a sub edx, eax
0045a68c cmp edx, ebp
0045a68e jle 0x45a602
0045a694 mov edx, dword ptr [esp + 0x20]
0045a698 add esi, 2
0045a69b add eax, ecx
0045a69d mov cx, word ptr [edx + esi*2]
0045a6a1 cmp cx, 0xffff
0045a6a6 jne 0x45a6b5
0045a6a8 mov ecx, dword ptr [esp + 0x18]
0045a6ac add esi, 2
0045a6af xor eax, eax
0045a6b1 inc ecx
0045a6b2 inc ebx
0045a6b3 jmp 0x45a701
0045a6b5 cmp dword ptr [esp + 0x24], ebx
0045a6b9 movzx ecx, cx
0045a6bc jne 0x45a6f2
0045a6be mov dl, byte ptr [esp + 0x12]
0045a6c2 test dl, dl
0045a6c4 jne 0x45a6e0
0045a6c6 lea edx, [eax + edi]
0045a6c9 cmp edx, ebp
0045a6cb jg 0x45a6f2
0045a6cd lea edx, [ecx + eax]
0045a6d0 add edx, edi
0045a6d2 cmp edx, ebp
0045a6d4 jl 0x45a6f2
0045a6d6 pop esi
0045a6d7 pop ebp
0045a6d8 pop edi
0045a6d9 mov al, 1
0045a6db pop ebx
0045a6dc pop ecx
0045a6dd ret 0x20
0045a6e0 mov edx, edi
0045a6e2 sub edx, eax
0045a6e4 cmp edx, ebp
0045a6e6 jl 0x45a6f2
0045a6e8 mov edx, edi
0045a6ea sub edx, ecx
0045a6ec sub edx, eax
0045a6ee cmp edx, ebp
0045a6f0 jle 0x45a6d6
0045a6f2 mov edx, dword ptr [esp + 0x20]
0045a6f6 add eax, ecx
0045a6f8 lea esi, [esi + ecx + 1]
0045a6fc mov ecx, dword ptr [esp + 0x18]
0045a700 inc ecx
0045a701 cmp ecx, dword ptr [esp + 0x28]
0045a705 mov dword ptr [esp + 0x18], ecx
0045a709 jl 0x45a650
0045a70f pop esi
0045a710 pop ebp
0045a711 pop edi
0045a712 xor al, al
0045a714 pop ebx
0045a715 pop ecx
0045a716 ret 0x20
0045a719 int3 
0045a71a int3 
0045a71b int3 
0045a71c int3 
0045a71d int3 
0045a71e int3 
0045a71f int3 
0045a720 mov eax, ecx
0045a722 xor ecx, ecx
0045a724 mov word ptr [eax], cx
0045a727 mov byte ptr [eax + 8], cl
0045a72a mov dword ptr [eax + 4], ecx
0045a72d mov dword ptr [eax + 0xc], ecx
