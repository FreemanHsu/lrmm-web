00442c94 mov ecx, 0x19
00442c99 lea esi, [esp + 0x30]
00442c9d rep movsd dword ptr es:[edi], dword ptr [esi]
00442c9f push 1
00442ca1 push 0x101
00442ca6 lea ecx, [esp + 0x38]
00442caa push ecx
00442cab movsb byte ptr es:[edi], byte ptr [esi]
00442cac mov ecx, 0x19f32c8
00442cb1 mov byte ptr [ebp + 0xff], 0
00442cb8 call 0x448a30
00442cbd push 1
00442cbf push 0x65
00442cc1 lea esi, [ebp + 0x36]
00442cc4 push esi
00442cc5 mov ecx, 0x19f32c8
00442cca call 0x448a30
00442ccf mov al, byte ptr [esp + 0x30]
00442cd3 test al, al
00442cd5 jne 0x442cda
00442cd7 mov byte ptr [esi], 0
00442cda push 1
00442cdc lea eax, [ebp + 0x100]
00442ce2 push 4
00442ce4 push eax
00442ce5 mov ecx, 0x19f32c8
00442cea mov dword ptr [esp + 0x24], eax
00442cee call 0x448a30
00442cf3 push 1
00442cf5 lea eax, [ebp + 0x104]
00442cfb push 4
00442cfd push eax
00442cfe mov ecx, 0x19f32c8
00442d03 mov dword ptr [esp + 0x2c], eax
00442d07 call 0x448a30
00442d0c push 1
00442d0e push 4
00442d10 lea edx, [ebp + 0x108]
00442d16 push edx
00442d17 mov ecx, 0x19f32c8
00442d1c call 0x448a30
00442d21 push 1
00442d23 push 4
00442d25 lea eax, [ebp + 0x10c]
00442d2b push eax
00442d2c mov ecx, 0x19f32c8
00442d31 call 0x448a30
00442d36 push 1
00442d38 push 4
00442d3a lea ecx, [ebp + 0x110]
00442d40 push ecx
00442d41 mov ecx, 0x19f32c8
00442d46 call 0x448a30
00442d4b push 1
00442d4d push 4
00442d4f lea edx, [ebp + 0x114]
00442d55 push edx
00442d56 mov ecx, 0x19f32c8
00442d5b call 0x448a30
00442d60 mov eax, dword ptr [esp + 0x2c]
00442d64 push ebp
00442d65 push eax
00442d66 mov ecx, ebx
00442d68 call 0x4416b0
00442d6d push 1
00442d6f push 1
00442d71 lea ecx, [ebp + 0x119]
00442d77 push ecx
00442d78 mov ecx, 0x19f32c8
00442d7d call 0x448a30
00442d82 push 1
00442d84 push 1
00442d86 lea edx, [ebp + 0x19c]
00442d8c push edx
00442d8d mov ecx, 0x19f32c8
00442d92 call 0x448a30
00442d97 lea edi, [ebp + 0x14c]
00442d9d mov esi, 0xa
00442da2 push 1
00442da4 push 4
00442da6 lea eax, [edi - 0x28]
00442da9 push eax
00442daa mov ecx, 0x19f32c8
00442daf call 0x448a30
00442db4 push 1
00442db6 push 4
00442db8 push edi
00442db9 mov ecx, 0x19f32c8
00442dbe call 0x448a30
00442dc3 push 1
00442dc5 push 4
00442dc7 lea ecx, [edi + 0x28]
00442dca push ecx
00442dcb mov ecx, 0x19f32c8
00442dd0 call 0x448a30
00442dd5 add edi, 4
00442dd8 dec esi
00442dd9 jne 0x442da2
00442ddb push 1
00442ddd push 4
00442ddf lea edi, [ebp + 0x120]
00442de5 push edi
00442de6 mov ecx, 0x19f32c8
00442deb call 0x448a30
