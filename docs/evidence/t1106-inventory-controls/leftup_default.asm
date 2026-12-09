00491c3d mov al, byte ptr [0x19ec18c]
00491c42 test al, al
00491c44 je 0x491c4d
00491c46 mov byte ptr [0x19ec18c], 0
00491c4d pop edi
00491c4e pop ebp
00491c4f mov ecx, dword ptr [esp + 0x2dc8]
00491c56 pop esi
00491c57 mov dword ptr fs:[0], ecx
00491c5e mov ecx, dword ptr [esp + 0x2dc0]
00491c65 pop ebx
00491c66 xor ecx, esp
00491c68 call 0x4f724b
00491c6d add esp, 0x2dcc
00491c73 ret 
