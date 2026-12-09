004925f0 push ecx
004925f1 mov eax, dword ptr [0x52e43c]
004925f6 xor ecx, ecx
004925f8 mov dword ptr [0x19ece48], ecx
004925fe mov dword ptr [0x19ece4c], ecx
00492604 mov ecx, dword ptr [esp + 0x10]
00492608 xor eax, esp
0049260a lea edx, [ecx - 0x201]
00492610 cmp edx, 9
00492613 mov dword ptr [esp], eax
00492616 mov eax, dword ptr [esp + 0xc]
0049261a ja 0x4926a6
00492620 jmp dword ptr [edx*4 + 0x4926b4]
00492627 push ecx
00492628 push eax
00492629 mov eax, dword ptr [esp + 0x10]
0049262d push eax
0049262e call 0x482bb0
00492633 add esp, 0xc
00492636 mov ecx, dword ptr [esp]
00492639 xor ecx, esp
0049263b add esp, 4
0049263e jmp 0x4f724b
00492643 push ecx
00492644 mov ecx, dword ptr [esp + 0xc]
00492648 push eax
00492649 push ecx
0049264a call 0x4835e0
0049264f add esp, 0xc
00492652 mov ecx, dword ptr [esp]
00492655 xor ecx, esp
00492657 add esp, 4
0049265a jmp 0x4f724b
0049265f mov edx, dword ptr [esp + 8]
00492663 push ecx
00492664 push eax
00492665 push edx
00492666 call 0x486920
0049266b add esp, 0xc
0049266e mov ecx, dword ptr [esp]
00492671 xor ecx, esp
00492673 add esp, 4
00492676 jmp 0x4f724b
0049267b push ecx
0049267c push eax
0049267d mov eax, dword ptr [esp + 0x10]
00492681 push eax
00492682 call 0x48a520
00492687 add esp, 0xc
0049268a mov ecx, dword ptr [esp]
0049268d xor ecx, esp
0049268f add esp, 4
00492692 jmp 0x4f724b
00492697 push ecx
00492698 mov ecx, dword ptr [esp + 0xc]
0049269c push eax
0049269d push ecx
0049269e call 0x484690
004926a3 add esp, 0xc
004926a6 mov ecx, dword ptr [esp]
004926a9 xor ecx, esp
004926ab add esp, 4
004926ae jmp 0x4f724b
