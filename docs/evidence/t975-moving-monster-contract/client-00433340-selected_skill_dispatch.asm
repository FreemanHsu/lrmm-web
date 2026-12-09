00433340 push ecx
00433341 push esi
00433342 push edi
00433343 mov edi, ecx
00433345 mov esi, dword ptr [edi + 0x30]
00433348 test esi, esi
0043334a jne 0x43337c
0043334c push 0xff000000
00433351 push 0xffffff20
00433356 push 0x1c
00433358 push 1
0043335a call 0x42f190
0043335f add esp, 8
00433362 push eax
00433363 mov ecx, 0x5d40d0
00433368 call 0x432880
0043336d call dword ptr [0x51b220]
00433373 mov dword ptr [edi + 0x24], eax
00433376 pop edi
00433377 pop esi
00433378 pop ecx
00433379 ret 4
0043337c mov ax, word ptr [0x19ec16a]
00433382 cmp ax, 3
00433386 push ebx
00433387 jne 0x4333cb
00433389 movzx eax, word ptr [0x19ec168]
00433390 imul eax, eax, 0x1c
00433393 mov cl, byte ptr [eax + 0x891aac]
00433399 test cl, cl
0043339b je 0x433566
004333a1 mov cl, byte ptr [eax + 0x891ab0]
004333a7 movzx eax, byte ptr [eax + 0x891aad]
004333ae movzx edx, cl
004333b1 imul edx, edx, 0x32
004333b4 add eax, edx
004333b6 mov edx, dword ptr [eax*4 + 0xd2cb8c]
004333bd test edx, edx
004333bf jl 0x433566
004333c5 mov byte ptr [esp + 0xc], cl
004333c9 jmp 0x433438
004333cb jae 0x433566
004333d1 movzx eax, ax
004333d4 imul eax, eax, 0x1f8
004333da mov cl, byte ptr [eax + 0x896df4]
004333e0 test cl, cl
004333e2 je 0x433566
004333e8 movzx ecx, word ptr [eax + 0x896eba]
004333ef imul ecx, ecx, 0x34
004333f2 mov bl, byte ptr [ecx + 0x8a26a8]
004333f8 movzx ecx, word ptr [eax + 0x896f1e]
004333ff mov eax, 0x88888889
00433404 imul ecx
00433406 add edx, ecx
00433408 sar edx, 3
0043340b mov eax, edx
0043340d shr eax, 0x1f
00433410 add eax, edx
00433412 inc al
00433414 cmp al, 7
00433416 jbe 0x43341a
00433418 mov al, 7
0043341a movzx ecx, bl
0043341d imul ecx, ecx, 0x32
00433420 movzx edx, al
00433423 add ecx, edx
00433425 mov eax, dword ptr [ecx*4 + 0xd2cb8c]
0043342c test eax, eax
0043342e jl 0x433566
00433434 mov byte ptr [esp + 0xc], bl
00433438 movzx eax, word ptr [0x891a2c]
0043343f mov edx, dword ptr [esp + 0xc]
00433443 imul eax, eax, 0x94
00433449 xor ecx, ecx
0043344b mov cl, byte ptr [eax + 0x62dc8f]
00433451 push ecx
00433452 push esi
00433453 push edx
00433454 call 0x424e90
00433459 add esp, 0xc
0043345c test al, al
0043345e jne 0x43348b
00433460 push 0xff000000
00433465 push 0xffffff20
0043346a push 0x122
0043346f push 1
00433471 call 0x42f190
00433476 add esp, 8
00433479 push eax
0043347a mov ecx, 0x5d40d0
0043347f call 0x432880
00433484 pop ebx
00433485 pop edi
00433486 pop esi
00433487 pop ecx
00433488 ret 4
0043348b mov dl, byte ptr [esp + 0x14]
0043348f test dl, dl
00433491 mov ecx, dword ptr [edi + 0x30]
00433494 mov al, byte ptr [ecx + 0x48]
00433497 je 0x43350b
00433499 cmp al, 1
0043349b je 0x4334a1
0043349d cmp al, 2
0043349f jne 0x43350b
004334a1 movzx eax, word ptr [0x548964]
004334a8 cmp dword ptr [ecx + 0x28], eax
004334ab je 0x433566
004334b1 push ecx
004334b2 call 0x4263a0
004334b7 add esp, 4
004334ba test al, al
004334bc jne 0x4334cc
004334be push 0xff000000
004334c3 push 0xffffff20
004334c8 push 0x37
004334ca jmp 0x43346f
004334cc mov ax, word ptr [0x19ec16a]
004334d2 cmp ax, 3
004334d6 je 0x4334e9
004334d8 test ax, ax
004334db je 0x4334e9
004334dd cmp ax, 1
004334e1 je 0x4334e9
004334e3 cmp ax, 2
004334e7 jne 0x433511
004334e9 push 0x891770
004334ee call 0x4263a0
004334f3 add esp, 4
004334f6 test al, al
004334f8 jne 0x43350b
004334fa push 0xff000000
004334ff push 0xffffff20
00433504 push 0x38
00433506 jmp 0x43346f
0043350b mov ax, word ptr [0x19ec16a]
00433511 cmp ax, 3
00433515 mov ecx, dword ptr [edi + 0x30]
00433518 push ecx
00433519 jne 0x43353f
0043351b movzx edx, word ptr [0x19ec168]
00433522 imul edx, edx, 0x1c
00433525 xor eax, eax
00433527 mov al, byte ptr [edx + 0x891ab0]
0043352d mov ecx, 0x891770
00433532 push eax
00433533 call 0x41cbc0
00433538 pop ebx
00433539 pop edi
0043353a pop esi
0043353b pop ecx
0043353c ret 4
0043353f movzx eax, ax
00433542 imul eax, eax, 0x1f8
00433548 movzx edx, word ptr [eax + 0x896eba]
0043354f imul edx, edx, 0x34
00433552 xor ecx, ecx
00433554 mov cl, byte ptr [edx + 0x8a26a8]
0043355a push ecx
0043355b lea ecx, [eax + 0x896dd8]
00433561 call 0x41b6a0
00433566 pop ebx
00433567 pop edi
00433568 pop esi
00433569 pop ecx
0043356a ret 4
0043356d int3 
0043356e int3 
0043356f int3 
00433570 mov al, byte ptr [0x19ec160]
00433575 test al, al
00433577 je 0x4335af
00433579 mov eax, dword ptr [0x19ece80]
0043357e test eax, eax
00433580 je 0x4335af
00433582 mov al, byte ptr [0x19ec162]
00433587 test al, al
00433589 jne 0x43359a
0043358b call 0x433270
00433590 mov byte ptr [0x19ec160], 0
00433597 ret 4
0043359a cmp al, 2
0043359c jne 0x4335a8
0043359e mov eax, dword ptr [esp + 4]
004335a2 push eax
004335a3 call 0x433340
004335a8 mov byte ptr [0x19ec160], 0
004335af ret 4
