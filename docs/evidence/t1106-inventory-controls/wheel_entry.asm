00482bb0 push ecx
00482bb1 mov eax, dword ptr [0x52e43c]
00482bb6 xor eax, esp
00482bb8 mov dword ptr [esp], eax
00482bbb mov eax, dword ptr [esp + 8]
00482bbf cmp eax, 0x21e
00482bc4 push ebx
00482bc5 push esi
00482bc6 jg 0x483015
00482bcc je 0x483195
00482bd2 cmp eax, 0x12c
00482bd7 jg 0x482f0a
00482bdd cmp eax, 0x123
00482be2 jge 0x482ddf
00482be8 cmp eax, 0xaf
00482bed jg 0x482d6e
00482bf3 je 0x483195
00482bf9 add eax, -0xd
00482bfc cmp eax, 0x9f
00482c01 ja 0x483277
00482c07 movzx eax, byte ptr [eax + 0x483298]
00482c0e jmp dword ptr [eax*4 + 0x483288]
