00442e60 mov ecx, dword ptr [ebx + 0xc]
00442e63 mov edx, dword ptr [esp + 0x10]
00442e67 mov ebp, dword ptr [edx + ecx + 0x11c]
00442e6e mov edx, dword ptr [esp + 0x18]
00442e72 mov eax, dword ptr [esp + 0x28]
00442e76 add ebp, edx
00442e78 mov dword ptr [ebp], eax
00442e7b inc eax
00442e7c push 1
00442e7e mov dword ptr [esp + 0x2c], eax
00442e82 push 0x65
00442e84 lea eax, [esp + 0x38]
00442e88 push eax
00442e89 mov ecx, 0x19f32c8
00442e8e call 0x448a30
00442e93 lea eax, [esp + 0x30]
00442e97 lea esi, [ebp + 4]
00442e9a mov ecx, eax
00442e9c sub esi, ecx
00442e9e mov edi, edi
00442ea0 mov cl, byte ptr [eax]
00442ea2 mov byte ptr [esi + eax], cl
00442ea5 inc eax
00442ea6 test cl, cl
00442ea8 jne 0x442ea0
