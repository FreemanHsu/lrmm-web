00481bd0 mov eax, dword ptr [esp + 4]
00481bd4 mov ecx, dword ptr [0x19f32b0]
00481bda push eax
00481bdb call 0x4409a0
00481be0 test eax, eax
00481be2 je 0x481bf3
00481be4 mov ecx, dword ptr [esp + 8]
00481be8 push ecx
00481be9 mov ecx, eax
00481beb call 0x4038e0
00481bf0 mov al, 1
00481bf2 ret 
00481bf3 xor al, al
00481bf5 ret 
