004803f0 push ebx
004803f1 call edi
004803f3 mov dword ptr [0x5ef410], eax
004803f8 push ebx
004803f9 call 0x495fd0
004803fe push 0x274
00480403 call 0x4f5aac
00480408 add esp, 8
0048040b mov dword ptr [esp + 0x14], eax
0048040f cmp eax, ebx
00480411 mov dword ptr [esp + 0x20], 0x10
00480419 je 0x480424
0048041b mov ecx, eax
0048041d call 0x4afb10
00480422 jmp 0x480426
00480424 xor eax, eax
00480426 mov dword ptr [0x19f6d70], eax
0048042b mov edx, dword ptr [eax]
0048042d mov ecx, eax
0048042f mov dword ptr [esp + 0x20], esi
00480433 call dword ptr [edx]
00480435 mov ecx, dword ptr [0x19f32b0]
0048043b push 0x469200
00480440 push 0x49a
00480445 call 0x440ba0
0048044a mov ecx, dword ptr [0x19f32b0]
00480450 push 0x469210
00480455 push 0x49a
0048045a call 0x440c20
0048045f push 0x274
00480464 call 0x4f5aac
00480469 add esp, 4
0048046c mov dword ptr [esp + 0x14], eax
00480470 cmp eax, ebx
00480472 mov dword ptr [esp + 0x20], 0x11
0048047a je 0x480485
0048047c mov ecx, eax
0048047e call 0x4ae420
00480483 jmp 0x480487
00480485 xor eax, eax
00480487 mov dword ptr [0x19f729c], eax
0048048c mov edx, dword ptr [eax]
0048048e mov ecx, eax
00480490 mov dword ptr [esp + 0x20], esi
00480494 call dword ptr [edx]
00480496 mov ecx, dword ptr [0x19f32b0]
0048049c push 0x469220
