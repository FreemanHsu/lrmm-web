004038e0 push esi
004038e1 mov esi, ecx
004038e3 mov al, byte ptr [esi + 0x119]
004038e9 test al, al
004038eb jne 0x40390d
004038ed mov eax, dword ptr [esi + 0x1b4]
004038f3 test eax, eax
004038f5 je 0x40391b
004038f7 push ebx
004038f8 mov bl, byte ptr [esp + 0xc]
004038fc test bl, bl
004038fe je 0x403902
00403900 call eax
00403902 mov byte ptr [esi + 0x119], bl
00403908 pop ebx
00403909 pop esi
0040390a ret 4
0040390d mov al, byte ptr [esp + 8]
00403911 mov byte ptr [esi + 0x119], al
00403917 pop esi
00403918 ret 4
0040391b mov cl, byte ptr [esp + 8]
0040391f mov byte ptr [esi + 0x119], cl
00403925 pop esi
00403926 ret 4
