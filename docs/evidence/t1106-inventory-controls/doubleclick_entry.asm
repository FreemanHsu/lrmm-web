004835e0 push ebp
004835e1 mov ebp, esp
004835e3 and esp, 0xfffffff8
004835e6 push -1
004835e8 push 0x518ac8
004835ed mov eax, dword ptr fs:[0]
004835f3 push eax
004835f4 mov dword ptr fs:[0], esp
004835fb push ecx
004835fc mov eax, 0x2ce4
00483601 call 0x4f7260
00483606 mov eax, dword ptr [0x52e43c]
0048360b push ebx
0048360c mov ebx, dword ptr [ebp + 8]
0048360f xor eax, ebp
00483611 cmp ebx, 0xab
00483617 push esi
00483618 mov dword ptr [esp + 0x2ce8], eax
0048361f push edi
00483620 jg 0x483c1c
00483626 cmp ebx, 0xa2
0048362c jge 0x483bab
00483632 lea eax, [ebx - 0x88]
00483638 cmp eax, 0x10
0048363b ja 0x484640
00483641 movzx eax, byte ptr [eax + 0x484678]
00483648 jmp dword ptr [eax*4 + 0x484664]
