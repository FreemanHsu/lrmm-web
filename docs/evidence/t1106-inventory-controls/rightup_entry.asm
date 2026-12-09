00484690 push ebp
00484691 mov ebp, esp
00484693 and esp, 0xfffffff8
00484696 push -1
00484698 push 0x518af6
0048469d mov eax, dword ptr fs:[0]
004846a3 push eax
004846a4 mov dword ptr fs:[0], esp
004846ab push ecx
004846ac mov eax, 0x2de4
004846b1 call 0x4f7260
004846b6 mov eax, dword ptr [0x52e43c]
004846bb mov ecx, dword ptr [0x19f6d70]
004846c1 push ebx
004846c2 mov ebx, dword ptr [ebp + 8]
004846c5 push esi
004846c6 mov esi, dword ptr [ebp + 0xc]
004846c9 xor eax, ebp
004846cb test ecx, ecx
004846cd push edi
004846ce mov edi, dword ptr [ebp + 0x10]
004846d1 mov dword ptr [esp + 0x2dec], eax
004846d8 mov dword ptr [esp + 0x14], 0
004846e0 je 0x4846ea
004846e2 mov eax, dword ptr [ecx]
004846e4 push edi
004846e5 push esi
004846e6 push ebx
004846e7 call dword ptr [eax + 0xc]
004846ea mov ecx, dword ptr [0x19f729c]
004846f0 test ecx, ecx
004846f2 je 0x4846fc
004846f4 mov edx, dword ptr [ecx]
004846f6 push edi
004846f7 push esi
004846f8 push ebx
004846f9 call dword ptr [edx + 0xc]
004846fc cmp ebx, 0xdb
00484702 jg 0x484cd4
00484708 cmp ebx, 0xd7
0048470e jge 0x484c35
00484714 lea eax, [ebx - 0x1d]
00484717 cmp eax, 0xa4
0048471c ja 0x485de5
00484722 movzx eax, byte ptr [eax + 0x485e40]
00484729 jmp dword ptr [eax*4 + 0x485e08]
