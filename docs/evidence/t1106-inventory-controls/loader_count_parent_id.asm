00442b90 sub esp, 0x128
00442b96 mov eax, dword ptr [0x52e43c]
00442b9b xor eax, esp
00442b9d push ebx
00442b9e push ebp
00442b9f push esi
00442ba0 push edi
00442ba1 mov edi, dword ptr [esp + 0x13c]
00442ba8 mov dword ptr [esp + 0x134], eax
00442baf mov ebx, ecx
00442bb1 mov dword ptr [esp + 0x2c], edi
00442bb5 xor esi, esi
00442bb7 call 0x442040
00442bbc push esi
00442bbd push edi
00442bbe push 0x51d000
00442bc3 push 0x51b789
00442bc8 mov ecx, 0x19f32c8
00442bcd call 0x448810
00442bd2 test eax, eax
00442bd4 je 0x443074
00442bda push 1
00442bdc push 4
00442bde lea ebp, [ebx + 0x6eac]
00442be4 push ebp
00442be5 mov ecx, 0x19f32c8
00442bea call 0x448a30
00442bef mov eax, dword ptr [ebp]
00442bf2 test eax, eax
00442bf4 je 0x443074
00442bfa imul eax, eax, 0x1bc
00442c00 push eax
00442c01 call 0x4f9e40
00442c06 mov ecx, dword ptr [ebp]
00442c09 imul ecx, ecx, 0x1bc
00442c0f mov edx, ecx
00442c11 mov edi, eax
00442c13 shr ecx, 2
00442c16 xor eax, eax
00442c18 mov dword ptr [ebx + 0xc], edi
00442c1b rep stosd dword ptr es:[edi], eax
00442c1d mov ecx, edx
00442c1f and ecx, 3
00442c22 rep stosb byte ptr es:[edi], al
00442c24 mov eax, dword ptr [ebp]
00442c27 add esp, 4
00442c2a test eax, eax
00442c2c mov dword ptr [esp + 0x14], esi
00442c30 jle 0x443074
00442c36 mov dword ptr [esp + 0x10], esi
00442c3a lea ebx, [ebx]
00442c40 mov ebp, dword ptr [ebx + 0xc]
00442c43 mov edi, dword ptr [esp + 0x10]
00442c47 push 1
00442c49 add ebp, edi
00442c4b mov dword ptr [ebp], esi
00442c4e push 0x65
00442c50 lea eax, [esp + 0x38]
00442c54 inc esi
00442c55 push eax
00442c56 mov ecx, 0x19f32c8
00442c5b mov dword ptr [esp + 0x34], esi
00442c5f call 0x448a30
00442c64 lea eax, [esp + 0x30]
00442c68 mov edx, eax
00442c6a mov ecx, ebp
00442c6c sub ecx, edx
00442c6e lea edx, [ecx + 4]
00442c71 mov cl, byte ptr [eax]
00442c73 mov byte ptr [edx + eax], cl
00442c76 inc eax
00442c77 test cl, cl
00442c79 jne 0x442c71
00442c7b push 1
00442c7d push 0x65
00442c7f lea eax, [esp + 0x38]
00442c83 push eax
00442c84 mov ecx, 0x19f32c8
00442c89 call 0x448a30
00442c8e lea edi, [ebp + 0x9b]
