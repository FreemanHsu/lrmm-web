00434ba0 mov eax, dword ptr [0x19ec17c]
00434ba5 push ebx
00434ba6 push ebp
00434ba7 push esi
00434ba8 mov esi, dword ptr [eax]
00434baa mov ebp, eax
00434bac cmp esi, ebp
00434bae push edi
00434baf mov ebx, ecx
00434bb1 je 0x434c32
00434bb3 mov al, byte ptr [esi + 0x15]
00434bb6 test al, al
00434bb8 mov ecx, esi
00434bba jne 0x434bfb
00434bbc mov eax, dword ptr [esi + 8]
00434bbf mov dl, byte ptr [eax + 0x15]
00434bc2 test dl, dl
00434bc4 jne 0x434bde
00434bc6 mov esi, eax
00434bc8 mov eax, dword ptr [esi]
00434bca mov dl, byte ptr [eax + 0x15]
00434bcd test dl, dl
00434bcf jne 0x434bfb
00434bd1 mov esi, eax
00434bd3 mov eax, dword ptr [esi]
00434bd5 mov dl, byte ptr [eax + 0x15]
00434bd8 test dl, dl
00434bda je 0x434bd1
00434bdc jmp 0x434bfb
00434bde mov eax, dword ptr [esi + 4]
00434be1 mov dl, byte ptr [eax + 0x15]
00434be4 test dl, dl
00434be6 jne 0x434bf9
00434be8 cmp esi, dword ptr [eax + 8]
00434beb jne 0x434bf9
00434bed mov esi, eax
00434bef mov eax, dword ptr [eax + 4]
00434bf2 mov dl, byte ptr [eax + 0x15]
00434bf5 test dl, dl
00434bf7 je 0x434be8
00434bf9 mov esi, eax
00434bfb mov edi, dword ptr [ecx + 0x10]
00434bfe mov eax, dword ptr [0x19ece54]
00434c03 mov ecx, dword ptr [0x8bc6b4]
00434c09 mov edx, dword ptr [0x19ece50]
00434c0f add ecx, eax
00434c11 mov eax, dword ptr [0x8bc6b0]
00434c16 push ecx
00434c17 add eax, edx
00434c19 push eax
00434c1a mov ecx, edi
00434c1c call 0x451180
00434c21 test al, al
00434c23 je 0x434c2e
00434c25 cmp byte ptr [edi + 0x108], 1
00434c2c jne 0x434c3b
00434c2e cmp esi, ebp
00434c30 jne 0x434bb3
00434c32 pop edi
00434c33 pop esi
00434c34 pop ebp
00434c35 xor eax, eax
00434c37 pop ebx
00434c38 ret 8
00434c3b mov ecx, dword ptr [esp + 0x14]
00434c3f mov dword ptr [ebx + 0x30], edi
00434c42 pop edi
00434c43 pop esi
00434c44 mov byte ptr [ecx], 1
00434c47 pop ebp
00434c48 mov byte ptr [ebx + 0x2c], 6
00434c4c mov eax, 1
00434c51 pop ebx
00434c52 ret 8
