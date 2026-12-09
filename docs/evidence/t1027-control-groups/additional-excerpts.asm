
; record67_all 0x402ef0..0x402f51
00402ef0 sub esp, 0x7c
00402ef3 mov eax, dword ptr [0x52e43c]
00402ef8 mov ecx, dword ptr [esp + 0x80]
00402eff xor eax, esp
00402f01 push esi
00402f02 push edi
00402f03 mov dword ptr [esp + 0x80], eax
00402f0a push 0x78
00402f0c lea eax, [esp + 0xc]
00402f10 push eax
00402f11 call 0x451760
00402f16 sub esp, 0x78
00402f19 mov edi, esp
00402f1b mov ecx, 0x1e
00402f20 lea esi, [esp + 0x80]
00402f27 rep movsd dword ptr es:[edi], dword ptr [esi]
00402f29 mov ecx, 0x891770
00402f2e call 0x41d360
00402f33 mov ecx, 0x891770
00402f38 call 0x41d2d0
00402f3d mov ecx, dword ptr [esp + 0x80]
00402f44 pop edi
00402f45 pop esi
00402f46 xor ecx, esp
00402f48 call 0x4f724b
00402f4d add esp, 0x7c
00402f50 ret 

; remove53 0x403b10..0x403b45
00403b10 push ecx
00403b11 mov ecx, dword ptr [esp + 8]
00403b15 call 0x4516c0
00403b1a cmp al, 3
00403b1c mov byte ptr [esp], al
00403b1f jae 0x403b43
00403b21 movzx ecx, al
00403b24 imul ecx, ecx, 0x1f8
00403b2a add ecx, 0x896dd8
00403b30 call 0x450e50
00403b35 mov eax, dword ptr [esp]
00403b38 push eax
00403b39 mov ecx, 0x891770
00403b3e call 0x41b990
00403b43 pop ecx
00403b44 ret 

; recall8e 0x414080..0x414125
00414080 sub esp, 0xc
00414083 push ebx
00414084 push ebp
00414085 mov ebp, dword ptr [esp + 0x18]
00414089 push esi
0041408a push edi
0041408b mov ecx, ebp
0041408d call 0x4516c0
00414092 mov bl, al
00414094 mov ecx, ebp
00414096 mov byte ptr [esp + 0x18], bl
0041409a call 0x4516c0
0041409f push 0
004140a1 mov byte ptr [esp + 0x14], al
004140a5 call 0x4f750d
004140aa movzx edi, bl
004140ad add esp, 4
004140b0 imul edi, edi, 0x1f8
004140b6 mov dword ptr [esp + 0x14], eax
004140ba lea esi, [edi + 0x896f88]
004140c0 mov ebx, 3
004140c5 mov eax, dword ptr [esp + 0x14]
004140c9 mov ecx, ebp
004140cb mov dword ptr [esi + 4], eax
004140ce call 0x451700
004140d3 mov dword ptr [esi], eax
004140d5 add esi, 0x18
004140d8 dec ebx
004140d9 jne 0x4140c5
004140db lea esi, [edi + 0x896dd8]
004140e1 mov ecx, esi
004140e3 call 0x450e50
004140e8 movzx ecx, byte ptr [esp + 0x10]
004140ed imul ecx, ecx, 0x1f8
004140f3 push esi
004140f4 add ecx, 0x8973c0
004140fa call 0x413d70
004140ff mov ecx, dword ptr [esp + 0x10]
00414103 push ecx
00414104 mov ecx, 0x891770
00414109 call 0x41c0a0
0041410e mov edx, dword ptr [esp + 0x18]
00414112 push edx
00414113 mov ecx, 0x891770
00414118 call 0x41b990
0041411d pop edi
0041411e pop esi
0041411f pop ebp
00414120 pop ebx
00414121 add esp, 0xc
00414124 ret 

; remove_actor 0x41b990..0x41b9c4
0041b990 xor eax, eax
0041b992 mov ax, word ptr [0x548964]
0041b998 push ebx
0041b999 mov ebx, dword ptr [esp + 8]
0041b99d push esi
0041b99e push ebx
0041b99f mov esi, ecx
0041b9a1 push eax
0041b9a2 call 0x42b080
0041b9a7 movzx ecx, bl
0041b9aa imul ecx, ecx, 0x1f8
0041b9b0 add esp, 8
0041b9b3 lea ecx, [ecx + esi + 0x5668]
0041b9ba call 0x450e50
0041b9bf pop esi
0041b9c0 pop ebx
0041b9c1 ret 4

; save_groups_context 0x4264b0..0x4265d5
004264b0 push ebp
004264b1 mov ebp, esp
004264b3 and esp, 0xfffffff8
004264b6 sub esp, 0x114
004264bc mov eax, dword ptr [0x52e43c]
004264c1 push ebx
004264c2 push esi
004264c3 push edi
004264c4 xor eax, ebp
004264c6 push 0
004264c8 push 0x51b9e4
004264cd mov dword ptr [esp + 0x124], eax
004264d4 mov byte ptr [0x19f72a8], 0
004264db call 0x4f8b02
004264e0 add esp, 8
004264e3 test eax, eax
004264e5 je 0x4264f4
004264e7 push 0
004264e9 push 0x51c12c
004264ee call dword ptr [0x51b140]
004264f4 xor eax, eax
004264f6 mov byte ptr [esp + 0x10], 0
004264fb mov ecx, 0x40
00426500 lea edi, [esp + 0x11]
00426504 rep stosd dword ptr es:[edi], eax
00426506 stosw word ptr es:[edi], ax
00426508 push 0x8919c8
0042650d stosb byte ptr es:[edi], al
0042650e lea eax, [esp + 0x14]
00426512 push 0x51c11c
00426517 push eax
00426518 call 0x4f7304
0042651d lea ecx, [esp + 0x1c]
00426521 push 0x51c118
00426526 push ecx
00426527 call 0x4f8de1
0042652c mov edi, eax
0042652e add esp, 0x14
00426531 test edi, edi
00426533 je 0x4265d5
00426539 mov esi, 0x637000
0042653e mov edi, edi
00426540 mov ebx, 0xa
00426545 push edi
00426546 push 1
00426548 lea edx, [esi + 4]
0042654b push 1
0042654d push edx
0042654e call 0x4f8df4
00426553 push edi
00426554 push 4
00426556 push 1
00426558 push esi
00426559 call 0x4f8df4
0042655e push edi
0042655f push 1
00426561 lea eax, [esi + 5]
00426564 push 1
00426566 push eax
00426567 call 0x4f8df4
0042656c push edi
0042656d push 1
0042656f lea ecx, [esi + 6]
00426572 push 1
00426574 push ecx
00426575 call 0x4f8df4
0042657a add esp, 0x40
0042657d add esi, 8
00426580 dec ebx
00426581 jne 0x426545
00426583 cmp esi, 0x6370a0
00426589 jl 0x426540
0042658b mov ebx, 0xd25378
00426590 xor esi, esi
00426592 push edi
00426593 push 1
00426595 lea edx, [ebx + esi]
00426598 push 1
0042659a push edx
0042659b call 0x4f8df4
004265a0 add esp, 0x10
004265a3 inc esi
004265a4 cmp esi, 4
004265a7 jl 0x426592
004265a9 add ebx, 4
004265ac cmp ebx, 0xd25398
004265b2 jl 0x426590
004265b4 mov al, byte ptr [0x8919e4]
004265b9 push edi
004265ba push 1
004265bc lea ecx, [esp + 0x17]
004265c0 push 1
004265c2 push ecx
004265c3 mov byte ptr [esp + 0x1f], al
004265c7 call 0x4f8df4
004265cc push edi
004265cd call 0x4f8c78
004265d2 add esp, 0x14

; load_groups_context 0x494370..0x494524
00494370 sub esp, 0x10c
00494376 mov eax, dword ptr [0x52e43c]
0049437b xor eax, esp
0049437d mov dword ptr [esp + 0x108], eax
00494384 movsx eax, word ptr [0xd2e50c]
0049438b lea eax, [eax + eax*2]
0049438e push ebx
0049438f shl eax, 4
00494392 push edi
00494393 add eax, 0xd2e486
00494398 push eax
00494399 lea ecx, [esp + 0x10]
0049439d push 0x51c11c
004943a2 push ecx
004943a3 call 0x4f7304
004943a8 lea edx, [esp + 0x18]
004943ac push 0x51bd24
004943b1 push edx
004943b2 call 0x4f8de1
004943b7 mov edi, eax
004943b9 add esp, 0x14
004943bc test edi, edi
004943be je 0x49447b
004943c4 push ebp
004943c5 push esi
004943c6 mov esi, 0x637000
004943cb mov ebx, 1
004943d0 mov ebp, 0xa
004943d5 push edi
004943d6 push ebx
004943d7 lea eax, [esi + 4]
004943da push ebx
004943db push eax
004943dc call 0x4f8cce
004943e1 push edi
004943e2 push 4
004943e4 push ebx
004943e5 push esi
004943e6 call 0x4f8cce
004943eb push edi
004943ec push ebx
004943ed lea ecx, [esi + 5]
004943f0 push ebx
004943f1 push ecx
004943f2 call 0x4f8cce
004943f7 push edi
004943f8 push ebx
004943f9 lea edx, [esi + 6]
004943fc push ebx
004943fd push edx
004943fe call 0x4f8cce
00494403 add esp, 0x40
00494406 add esi, 8
00494409 dec ebp
0049440a jne 0x4943d5
0049440c cmp esi, 0x6370a0
00494412 jl 0x4943d0
00494414 mov ebp, 0xd25378
00494419 lea esp, [esp]
00494420 xor esi, esi
00494422 push edi
00494423 push ebx
00494424 lea eax, [esi + ebp]
00494427 push ebx
00494428 push eax
00494429 call 0x4f8cce
0049442e add esp, 0x10
00494431 inc esi
00494432 cmp esi, 4
00494435 jl 0x494422
00494437 add ebp, 4
0049443a cmp ebp, 0xd25398
00494440 jl 0x494420
00494442 push edi
00494443 push ebx
00494444 lea ecx, [esp + 0x1b]
00494448 push ebx
00494449 push ecx
0049444a call 0x4f8cce
0049444f mov dl, byte ptr [esp + 0x23]
00494453 push edi
00494454 mov byte ptr [0x8919e4], dl
0049445a call 0x4f8c78
0049445f add esp, 0x14
00494462 pop esi
00494463 pop ebp
00494464 pop edi
00494465 pop ebx
00494466 mov ecx, dword ptr [esp + 0x108]
0049446d xor ecx, esp
0049446f call 0x4f724b
00494474 add esp, 0x10c
0049447a ret 
0049447b mov eax, 0x637000
00494480 mov ecx, 0xa
00494485 jmp 0x494490
00494487 lea esp, [esp]
0049448e mov edi, edi
00494490 mov byte ptr [eax + 4], 0
00494494 mov dword ptr [eax], 0
0049449a mov byte ptr [eax + 5], 0
0049449e mov byte ptr [eax + 6], 0
004944a2 add eax, 8
004944a5 dec ecx
004944a6 jne 0x494490
004944a8 cmp eax, 0x6370a0
004944ad jl 0x494480
004944af mov ecx, dword ptr [esp + 0x110]
004944b6 mov ebx, 1
004944bb pop edi
004944bc mov byte ptr [0xd2537b], bl
004944c2 mov byte ptr [0xd2537c], bl
004944c8 mov byte ptr [0xd25381], bl
004944ce mov byte ptr [0xd25386], bl
004944d4 mov byte ptr [0xd2538b], bl
004944da mov byte ptr [0xd25388], bl
004944e0 mov byte ptr [0xd2538f], bl
004944e6 mov byte ptr [0xd2538c], bl
004944ec mov byte ptr [0xd2538d], bl
004944f2 mov byte ptr [0xd25390], bl
004944f8 mov byte ptr [0xd25391], bl
004944fe mov byte ptr [0xd25392], bl
00494504 pop ebx
00494505 xor ecx, esp
00494507 mov dword ptr [0xd25394], 0x1010101
00494511 mov byte ptr [0x8919e4], 0
00494518 call 0x4f724b
0049451d add esp, 0x10c
00494523 ret 

; mouse_select_owner 0x48adfa..0x48ae2c
0048adfa push 0x2a
0048adfc mov ecx, 0x19ece48
0048ae01 call 0x44dd60
0048ae06 test eax, eax
0048ae08 jne 0x48ae20
0048ae0a lea ebx, [ebx]
0048ae10 movzx edx, al
0048ae13 inc eax
0048ae14 cmp eax, 4
0048ae17 mov byte ptr [edx + 0xd25374], 0
0048ae1e jl 0x48ae10
0048ae20 mov byte ptr [0xd25377], 1
0048ae27 jmp 0x491c3d

; mouse_select_pet 0x48af4f..0x48af8f
0048af4f push 0x2a
0048af51 mov ecx, 0x19ece48
0048af56 call 0x44dd60
0048af5b test eax, eax
0048af5d jne 0x48af70
0048af5f nop 
0048af60 movzx edx, al
0048af63 inc eax
0048af64 cmp eax, 4
0048af67 mov byte ptr [edx + 0xd25374], 0
0048af6e jl 0x48af60
0048af70 lea eax, [ebx - 0x30]
0048af73 cdq 
0048af74 and edx, 3
0048af77 add eax, edx
0048af79 sar eax, 2
0048af7c mov cl, 2
0048af7e sub cl, al
0048af80 movzx edx, cl
0048af83 mov byte ptr [edx + 0xd25374], 1
0048af8a jmp 0x491c3d

; rectangle_selection 0x434340..0x43449e
00434340 push -1
00434342 push 0x5176f6
00434347 mov eax, dword ptr fs:[0]
0043434d push eax
0043434e mov eax, 0x2bd4
00434353 mov dword ptr fs:[0], esp
0043435a call 0x4f7260
0043435f mov eax, dword ptr [0x52e43c]
00434364 xor eax, esp
00434366 push ebx
00434367 push ebp
00434368 push esi
00434369 mov dword ptr [esp + 0x2bdc], eax
00434370 mov eax, dword ptr [0x19ece7c]
00434375 push edi
00434376 xor edi, edi
00434378 cmp eax, edi
0043437a mov esi, ecx
0043437c jne 0x4344a3
00434382 push 0x2a
00434384 mov ecx, 0x19ece48
00434389 call 0x44dd60
0043438e test eax, eax
00434390 je 0x43439e
00434392 cmp dword ptr [0x19ece78], edi
00434398 jne 0x4344a3
0043439e mov al, byte ptr [esi + 0x21]
004343a1 test al, al
004343a3 mov ebx, 1
004343a8 je 0x434498
004343ae mov eax, dword ptr [0x8917a0]
004343b3 mov edx, dword ptr [0x8bc6b0]
004343b9 mov ecx, dword ptr [esi + 0x10]
004343bc sub eax, edx
004343be xor ebp, ebp
004343c0 cmp eax, ecx
004343c2 jl 0x4343f0
004343c4 cmp eax, dword ptr [esi + 0x18]
004343c7 jg 0x4343f0
004343c9 mov eax, dword ptr [0x8917a4]
004343ce mov edx, dword ptr [0x8bc6b4]
004343d4 mov ecx, dword ptr [esi + 0x14]
004343d7 sub eax, edx
004343d9 cmp eax, ecx
004343db jl 0x4343f0
004343dd cmp eax, dword ptr [esi + 0x1c]
004343e0 jg 0x4343f0
004343e2 mov byte ptr [esi + 0x37], bl
004343e5 mov ebp, ebx
004343e7 jmp 0x4343f0
004343e9 lea esp, [esp]
004343f0 push edi
004343f1 mov ecx, 0x891770
004343f6 call 0x41bf60
004343fb test eax, eax
004343fd je 0x434479
004343ff push edi
00434400 mov ecx, 0x891770
00434405 call 0x41bf60
0043440a mov eax, dword ptr [eax + 0x30]
0043440d mov edx, dword ptr [0x8bc6b0]
00434413 mov ecx, dword ptr [esi + 0x10]
00434416 sub eax, edx
00434418 cmp eax, ecx
0043441a jl 0x434479
0043441c push edi
0043441d mov ecx, 0x891770
00434422 call 0x41bf60
00434427 mov ecx, dword ptr [eax + 0x30]
0043442a mov edx, dword ptr [0x8bc6b0]
00434430 mov eax, dword ptr [esi + 0x18]
00434433 sub ecx, edx
00434435 cmp ecx, eax
00434437 jg 0x434479
00434439 push edi
0043443a mov ecx, 0x891770
0043443f call 0x41bf60
00434444 mov edx, dword ptr [eax + 0x34]
00434447 mov ecx, dword ptr [0x8bc6b4]
0043444d mov eax, dword ptr [esi + 0x14]
00434450 sub edx, ecx
00434452 cmp edx, eax
00434454 jl 0x434479
00434456 push edi
00434457 mov ecx, 0x891770
0043445c call 0x41bf60
00434461 mov eax, dword ptr [eax + 0x34]
00434464 mov edx, dword ptr [0x8bc6b4]
0043446a mov ecx, dword ptr [esi + 0x1c]
0043446d sub eax, edx
0043446f cmp eax, ecx
00434471 jg 0x434479
00434473 mov byte ptr [esi + edi + 0x34], bl
00434477 mov ebp, ebx
00434479 inc edi
0043447a cmp edi, 3
0043447d jl 0x4343f0
00434483 test ebp, ebp
00434485 jne 0x434498
00434487 mov eax, dword ptr [esi + 0x30]
0043448a test eax, eax
0043448c jne 0x434498
0043448e mov ecx, 0x891770
00434493 call 0x41d2d0
00434498 mov byte ptr [esi + 0x21], 0
0043449c xor edi, edi
