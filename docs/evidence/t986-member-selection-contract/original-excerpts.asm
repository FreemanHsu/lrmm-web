
default_groups 0x4944bc..0x494511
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

load_groups 0x494414..0x494442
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

save_groups 0x42658b..0x4265b4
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

ctrl_store 0x43458e..0x43471b
0043458e mov al, byte ptr [0x19ed0ac]
00434593 test al, al
00434595 je 0x4349cd
0043459b push 0x1d
0043459d mov ecx, 0x19ece48
004345a2 call 0x44dd60
004345a7 test eax, eax
004345a9 je 0x43471b
004345af push 2
004345b1 mov ecx, 0x19ece48
004345b6 call 0x44dd60
004345bb test eax, eax
004345bd je 0x4345dc
004345bf mov dl, byte ptr [esi + 0x34]
004345c2 mov al, byte ptr [esi + 0x35]
004345c5 mov cl, byte ptr [esi + 0x36]
004345c8 mov byte ptr [esi + 0x38], dl
004345cb mov dl, byte ptr [esi + 0x37]
004345ce mov byte ptr [esi + 0x39], al
004345d1 mov byte ptr [esi + 0x3a], cl
004345d4 mov byte ptr [esi + 0x3b], dl
004345d7 jmp 0x434965
004345dc push 3
004345de mov ecx, 0x19ece48
004345e3 call 0x44dd60
004345e8 test eax, eax
004345ea je 0x434609
004345ec mov al, byte ptr [esi + 0x34]
004345ef mov cl, byte ptr [esi + 0x35]
004345f2 mov dl, byte ptr [esi + 0x36]
004345f5 mov byte ptr [esi + 0x3c], al
004345f8 mov al, byte ptr [esi + 0x37]
004345fb mov byte ptr [esi + 0x3d], cl
004345fe mov byte ptr [esi + 0x3e], dl
00434601 mov byte ptr [esi + 0x3f], al
00434604 jmp 0x434965
00434609 push 4
0043460b mov ecx, 0x19ece48
00434610 call 0x44dd60
00434615 test eax, eax
00434617 je 0x434636
00434619 mov cl, byte ptr [esi + 0x34]
0043461c mov dl, byte ptr [esi + 0x35]
0043461f mov al, byte ptr [esi + 0x36]
00434622 mov byte ptr [esi + 0x40], cl
00434625 mov cl, byte ptr [esi + 0x37]
00434628 mov byte ptr [esi + 0x41], dl
0043462b mov byte ptr [esi + 0x42], al
0043462e mov byte ptr [esi + 0x43], cl
00434631 jmp 0x434965
00434636 push 5
00434638 mov ecx, 0x19ece48
0043463d call 0x44dd60
00434642 test eax, eax
00434644 je 0x434663
00434646 mov dl, byte ptr [esi + 0x34]
00434649 mov al, byte ptr [esi + 0x35]
0043464c mov cl, byte ptr [esi + 0x36]
0043464f mov byte ptr [esi + 0x44], dl
00434652 mov dl, byte ptr [esi + 0x37]
00434655 mov byte ptr [esi + 0x45], al
00434658 mov byte ptr [esi + 0x46], cl
0043465b mov byte ptr [esi + 0x47], dl
0043465e jmp 0x434965
00434663 push 6
00434665 mov ecx, 0x19ece48
0043466a call 0x44dd60
0043466f test eax, eax
00434671 je 0x434690
00434673 mov al, byte ptr [esi + 0x34]
00434676 mov cl, byte ptr [esi + 0x35]
00434679 mov dl, byte ptr [esi + 0x36]
0043467c mov byte ptr [esi + 0x48], al
0043467f mov al, byte ptr [esi + 0x37]
00434682 mov byte ptr [esi + 0x49], cl
00434685 mov byte ptr [esi + 0x4a], dl
00434688 mov byte ptr [esi + 0x4b], al
0043468b jmp 0x434965
00434690 push 7
00434692 mov ecx, 0x19ece48
00434697 call 0x44dd60
0043469c test eax, eax
0043469e je 0x4346bd
004346a0 mov cl, byte ptr [esi + 0x34]
004346a3 mov dl, byte ptr [esi + 0x35]
004346a6 mov al, byte ptr [esi + 0x36]
004346a9 mov byte ptr [esi + 0x4c], cl
004346ac mov cl, byte ptr [esi + 0x37]
004346af mov byte ptr [esi + 0x4d], dl
004346b2 mov byte ptr [esi + 0x4e], al
004346b5 mov byte ptr [esi + 0x4f], cl
004346b8 jmp 0x434965
004346bd push 8
004346bf mov ecx, 0x19ece48
004346c4 call 0x44dd60
004346c9 test eax, eax
004346cb je 0x4346ea
004346cd mov dl, byte ptr [esi + 0x34]
004346d0 mov al, byte ptr [esi + 0x35]
004346d3 mov cl, byte ptr [esi + 0x36]
004346d6 mov byte ptr [esi + 0x50], dl
004346d9 mov dl, byte ptr [esi + 0x37]
004346dc mov byte ptr [esi + 0x51], al
004346df mov byte ptr [esi + 0x52], cl
004346e2 mov byte ptr [esi + 0x53], dl
004346e5 jmp 0x434965
004346ea push 9
004346ec mov ecx, 0x19ece48
004346f1 call 0x44dd60
004346f6 test eax, eax
004346f8 je 0x434965
004346fe mov al, byte ptr [esi + 0x34]
00434701 mov cl, byte ptr [esi + 0x35]
00434704 mov dl, byte ptr [esi + 0x36]
00434707 mov byte ptr [esi + 0x54], al
0043470a mov al, byte ptr [esi + 0x37]
0043470d mov byte ptr [esi + 0x55], cl
00434710 mov byte ptr [esi + 0x56], dl
00434713 mov byte ptr [esi + 0x57], al
00434716 jmp 0x434965

restore_groups_and_all 0x43471b..0x4348a0
0043471b cmp dword ptr [0x1a1b540], edi
00434721 jne 0x434965
00434727 push 2
00434729 mov ecx, 0x19ece48
0043472e call 0x44dd50
00434733 test eax, eax
00434735 je 0x434754
00434737 mov cl, byte ptr [esi + 0x38]
0043473a mov dl, byte ptr [esi + 0x39]
0043473d mov al, byte ptr [esi + 0x3a]
00434740 mov byte ptr [esi + 0x34], cl
00434743 mov cl, byte ptr [esi + 0x3b]
00434746 mov byte ptr [esi + 0x35], dl
00434749 mov byte ptr [esi + 0x36], al
0043474c mov byte ptr [esi + 0x37], cl
0043474f jmp 0x4348a0
00434754 push 3
00434756 mov ecx, 0x19ece48
0043475b call 0x44dd50
00434760 test eax, eax
00434762 je 0x434781
00434764 mov dl, byte ptr [esi + 0x3c]
00434767 mov al, byte ptr [esi + 0x3d]
0043476a mov cl, byte ptr [esi + 0x3e]
0043476d mov byte ptr [esi + 0x34], dl
00434770 mov dl, byte ptr [esi + 0x3f]
00434773 mov byte ptr [esi + 0x35], al
00434776 mov byte ptr [esi + 0x36], cl
00434779 mov byte ptr [esi + 0x37], dl
0043477c jmp 0x4348a0
00434781 push 4
00434783 mov ecx, 0x19ece48
00434788 call 0x44dd50
0043478d test eax, eax
0043478f je 0x4347ae
00434791 mov al, byte ptr [esi + 0x40]
00434794 mov cl, byte ptr [esi + 0x41]
00434797 mov dl, byte ptr [esi + 0x42]
0043479a mov byte ptr [esi + 0x34], al
0043479d mov al, byte ptr [esi + 0x43]
004347a0 mov byte ptr [esi + 0x35], cl
004347a3 mov byte ptr [esi + 0x36], dl
004347a6 mov byte ptr [esi + 0x37], al
004347a9 jmp 0x4348a0
004347ae push 5
004347b0 mov ecx, 0x19ece48
004347b5 call 0x44dd50
004347ba test eax, eax
004347bc je 0x4347db
004347be mov cl, byte ptr [esi + 0x44]
004347c1 mov dl, byte ptr [esi + 0x45]
004347c4 mov al, byte ptr [esi + 0x46]
004347c7 mov byte ptr [esi + 0x34], cl
004347ca mov cl, byte ptr [esi + 0x47]
004347cd mov byte ptr [esi + 0x35], dl
004347d0 mov byte ptr [esi + 0x36], al
004347d3 mov byte ptr [esi + 0x37], cl
004347d6 jmp 0x4348a0
004347db push 6
004347dd mov ecx, 0x19ece48
004347e2 call 0x44dd50
004347e7 test eax, eax
004347e9 je 0x434808
004347eb mov dl, byte ptr [esi + 0x48]
004347ee mov al, byte ptr [esi + 0x49]
004347f1 mov cl, byte ptr [esi + 0x4a]
004347f4 mov byte ptr [esi + 0x34], dl
004347f7 mov dl, byte ptr [esi + 0x4b]
004347fa mov byte ptr [esi + 0x35], al
004347fd mov byte ptr [esi + 0x36], cl
00434800 mov byte ptr [esi + 0x37], dl
00434803 jmp 0x4348a0
00434808 push 7
0043480a mov ecx, 0x19ece48
0043480f call 0x44dd50
00434814 test eax, eax
00434816 je 0x434832
00434818 mov al, byte ptr [esi + 0x4c]
0043481b mov cl, byte ptr [esi + 0x4d]
0043481e mov dl, byte ptr [esi + 0x4e]
00434821 mov byte ptr [esi + 0x34], al
00434824 mov al, byte ptr [esi + 0x4f]
00434827 mov byte ptr [esi + 0x35], cl
0043482a mov byte ptr [esi + 0x36], dl
0043482d mov byte ptr [esi + 0x37], al
00434830 jmp 0x4348a0
00434832 push 8
00434834 mov ecx, 0x19ece48
00434839 call 0x44dd50
0043483e test eax, eax
00434840 je 0x43485c
00434842 mov cl, byte ptr [esi + 0x50]
00434845 mov dl, byte ptr [esi + 0x51]
00434848 mov al, byte ptr [esi + 0x52]
0043484b mov byte ptr [esi + 0x34], cl
0043484e mov cl, byte ptr [esi + 0x53]
00434851 mov byte ptr [esi + 0x35], dl
00434854 mov byte ptr [esi + 0x36], al
00434857 mov byte ptr [esi + 0x37], cl
0043485a jmp 0x4348a0
0043485c push 9
0043485e mov ecx, 0x19ece48
00434863 call 0x44dd50
00434868 test eax, eax
0043486a je 0x434886
0043486c mov dl, byte ptr [esi + 0x54]
0043486f mov al, byte ptr [esi + 0x55]
00434872 mov cl, byte ptr [esi + 0x56]
00434875 mov byte ptr [esi + 0x34], dl
00434878 mov dl, byte ptr [esi + 0x57]
0043487b mov byte ptr [esi + 0x35], al
0043487e mov byte ptr [esi + 0x36], cl
00434881 mov byte ptr [esi + 0x37], dl
00434884 jmp 0x4348a0
00434886 push 0x29
00434888 mov ecx, 0x19ece48
0043488d call 0x44dd50
00434892 test eax, eax
00434894 je 0x4348a0
00434896 mov ecx, 0x891770
0043489b call 0x41d2d0

select_all 0x41d2d0..0x41d30f
0041d2d0 push ebx
0041d2d1 push esi
0041d2d2 mov esi, ecx
0041d2d4 xor ebx, ebx
0041d2d6 mov cl, 1
0041d2d8 cmp bl, 3
0041d2db jae 0x41d300
0041d2dd movzx edx, bl
0041d2e0 mov eax, edx
0041d2e2 imul eax, eax, 0x1f8
0041d2e8 add eax, esi
0041d2ea cmp byte ptr [eax + 0x5684], 0
0041d2f1 je 0x41d300
0041d2f3 add eax, 0x5668
0041d2f8 je 0x41d300
0041d2fa mov byte ptr [edx + 0xd25374], cl
0041d300 inc ebx
0041d301 cmp ebx, 3
0041d304 jl 0x41d2d8
0041d306 pop esi
0041d307 mov byte ptr [0xd25377], cl
0041d30d pop ebx
0041d30e ret 

read_key 0x44dd50..0x44dd6a
0044dd50 mov eax, dword ptr [esp + 4]
0044dd54 movzx eax, byte ptr [eax + ecx + 0x164]
0044dd5c ret 4
0044dd5f int3 
0044dd60 mov eax, dword ptr [esp + 4]
0044dd64 movzx eax, byte ptr [eax + ecx + 0x64]
0044dd69 ret 4

key_edge 0x44deed..0x44df35
0044deed xor eax, eax
0044deef mov cl, 0x80
0044def1 cmp byte ptr [esi + eax + 0x64], bl
0044def5 jne 0x44df0e
0044def7 test byte ptr [esp + eax + 0x10], cl
0044defb je 0x44df0e
0044defd mov byte ptr [esi + eax + 0x164], 1
0044df05 mov byte ptr [esi + 0x264], 1
0044df0c jmp 0x44df15
0044df0e mov byte ptr [esi + eax + 0x164], bl
0044df15 test byte ptr [esp + eax + 0x10], cl
0044df19 je 0x44df29
0044df1b mov byte ptr [esi + eax + 0x64], 1
0044df20 mov byte ptr [esi + 0x264], 1
0044df27 jmp 0x44df2d
0044df29 mov byte ptr [esi + eax + 0x64], bl
0044df2d inc eax
0044df2e cmp eax, 0x100
0044df33 jl 0x44def1

text_input 0x41572c..0x41579f
0041572c mov ecx, dword ptr [0x1a1b540]
00415732 test ecx, ecx
00415734 je 0x41579f
00415736 cmp edi, 9
00415739 je 0x4159ff
0041573f cmp edi, 0xd
00415742 je 0x41576e
00415744 cmp edi, 0x1b
00415747 je 0x41576e
00415749 mov ecx, dword ptr [ecx + 0x10]
0041574c push edi
0041574d call 0x43eea0
00415752 mov ecx, dword ptr [0x1a1b540]
00415758 call 0x496010
0041575d push ebx
0041575e push edi
0041575f push esi
00415760 push ebp
00415761 call dword ptr [0x51b28c]
00415767 pop edi
00415768 pop ebp
00415769 pop ebx
0041576a pop esi
0041576b ret 0x10
0041576e mov eax, dword ptr [ecx + 0x14]
00415771 test eax, eax
00415773 je 0x415781
00415775 push edi
00415776 call eax
00415778 mov ecx, dword ptr [0x1a1b540]
0041577e add esp, 4
00415781 test ecx, ecx
00415783 je 0x4159ff
00415789 call 0x496010
0041578e push ebx
0041578f push edi
00415790 push esi
00415791 push ebp
00415792 call dword ptr [0x51b28c]
00415798 pop edi
00415799 pop ebp
0041579a pop ebx
0041579b pop esi
0041579c ret 0x10

focus_setter 0x495fd0..0x496010
00495fd0 mov eax, dword ptr [0x1a1b540]
00495fd5 test eax, eax
00495fd7 je 0x495fdc
00495fd9 mov byte ptr [eax], 0
00495fdc mov eax, dword ptr [esp + 4]
00495fe0 test eax, eax
00495fe2 mov dword ptr [0x1a1b540], eax
00495fe7 je 0x49600f
00495fe9 mov ecx, dword ptr [eax + 8]
00495fec push ecx
00495fed mov ecx, dword ptr [eax + 0x10]
00495ff0 call 0x43e280
00495ff5 mov eax, dword ptr [0x1a1b540]
00495ffa mov edx, dword ptr [eax + 0x10]
00495ffd mov eax, dword ptr [eax + 4]
00496000 mov dword ptr [edx + 0x53ac], eax
00496006 mov ecx, dword ptr [0x1a1b540]
0049600c mov byte ptr [ecx], 1
0049600f ret 

top_ui_gate 0x434f17..0x434f36
00434f17 mov ecx, dword ptr [0x19f32b0]
00434f1d push 0x16d
00434f22 call 0x4409a0
00434f27 cmp byte ptr [eax + 0x119], bl
00434f2d jne 0x43502c
00434f33 mov dword ptr [esi + 0x30], ebx

selection_marker 0x4330d0..0x43318f
004330d0 mov al, byte ptr [esi + ebp + 0x34]
004330d4 test al, al
004330d6 je 0x43317f
004330dc cmp esi, 3
004330df jne 0x433110
004330e1 movzx ecx, word ptr [ebp + 0x2a]
004330e5 mov eax, dword ptr [0x8bc6b4]
004330ea mov edx, dword ptr [0x8917a4]
004330f0 push ecx
004330f1 sub edx, eax
004330f3 mov eax, dword ptr [0x8917a0]
004330f8 push 0
004330fa push 0
004330fc sub edx, 0x3c
004330ff push edx
00433100 sub eax, dword ptr [0x8bc6b0]
00433106 push eax
00433107 mov ecx, edi
00433109 call 0x45b870
0043310e jmp 0x43317f
00433110 push esi
00433111 mov ecx, 0x891770
00433116 call 0x41bf60
0043311b test eax, eax
0043311d je 0x43317f
0043311f mov eax, esi
00433121 imul eax, eax, 0x1f8
00433127 mov cl, byte ptr [eax + 0x896df4]
0043312d test cl, cl
0043312f je 0x43317f
00433131 cmp byte ptr [eax + 0x896ee0], 1
00433138 je 0x43317f
0043313a push esi
0043313b mov ecx, 0x891770
00433140 call 0x41bf60
00433145 push esi
00433146 mov ecx, 0x891770
0043314b mov edi, eax
0043314d call 0x41bf60
00433152 movzx ecx, word ptr [ebp + 0x2a]
00433156 mov edx, dword ptr [edi + 0x34]
00433159 mov edi, dword ptr [0x8bc6b4]
0043315f mov eax, dword ptr [eax + 0x30]
00433162 push ecx
00433163 push 0
00433165 sub edx, edi
00433167 push 0
00433169 sub edx, 0x3c
0043316c push edx
0043316d sub eax, dword ptr [0x8bc6b0]
00433173 push eax
00433174 mov ecx, ebx
00433176 call 0x45b870
0043317b mov edi, dword ptr [esp + 0x10]
0043317f inc esi
00433180 cmp esi, 4
00433183 jl 0x4330d0
00433189 pop edi
0043318a pop esi
0043318b pop ebp
0043318c pop ebx
0043318d pop ecx
0043318e ret 

move_selection 0x433d10..0x433dcf
00433d10 mov al, byte ptr [edi + 0x35]
00433d13 cmp byte ptr [edi + 0x34], al
00433d16 jne 0x433dc8
00433d1c mov cl, byte ptr [edi + 0x36]
00433d1f cmp al, cl
00433d21 jne 0x433dc8
00433d27 cmp cl, byte ptr [edi + 0x37]
00433d2a jne 0x433dc8
00433d30 mov byte ptr [edi + 0x22], 0
00433d34 call dword ptr [0x51b220]
00433d3a mov dword ptr [edi + 0x24], eax
00433d3d cmp byte ptr [0x8919d8], 2
00433d44 jne 0x433d6b
00433d46 push 0xff000000
00433d4b push 0xffffff20
00433d50 push 0x39
00433d52 push ebx
00433d53 call 0x42f190
00433d58 add esp, 8
00433d5b push eax
00433d5c mov ecx, 0x5d40d0
00433d61 call 0x432880
00433d66 jmp 0x433eb5
00433d6b mov ecx, 0x891770
00433d70 call 0x418910
00433d75 test al, al
00433d77 je 0x433da1
00433d79 push 0xff000000
00433d7e push 0xffffff20
00433d83 push 0x10a
00433d88 push ebx
00433d89 call 0x42f190
00433d8e add esp, 8
00433d91 push eax
00433d92 mov ecx, 0x5d40d0
00433d97 call 0x432880
00433d9c jmp 0x433eb5
00433da1 mov al, byte ptr [0x8919d8]
00433da6 test al, al
00433da8 jne 0x433eb5
00433dae mov eax, dword ptr [esp + 0x10]
00433db2 mov ecx, dword ptr [esp + 0xc]
00433db6 push esi
00433db7 push eax
00433db8 push ecx
00433db9 mov ecx, 0x891770
00433dbe call 0x41c4b0
00433dc3 jmp 0x433eb5
00433dc8 mov al, byte ptr [edi + 0x37]
00433dcb push ebp
00433dcc xor ebp, ebp
00433dce test al, al

move_each_pet 0x433e30..0x433ea6
00433e30 mov al, byte ptr [0x8919d8]
00433e35 test al, al
00433e37 jne 0x433e4f
00433e39 mov edx, dword ptr [esp + 0x14]
00433e3d mov eax, dword ptr [esp + 0x10]
00433e41 push edx
00433e42 push eax
00433e43 mov ecx, 0x891770
00433e48 call 0x41b9f0
00433e4d mov ebp, ebx
00433e4f lea ecx, [esp + 0x18]
00433e53 call 0x451960
00433e58 mov byte ptr [esp + 0x28], bl
00433e5c lea esp, [esp]
00433e60 mov al, byte ptr [edi + esi + 0x34]
00433e64 test al, al
00433e66 je 0x433ea0
00433e68 test ebp, ebp
00433e6a je 0x433e8a
00433e6c mov edx, dword ptr [esp + 0x14]
00433e70 mov ecx, dword ptr [esp + 0x10]
00433e74 mov eax, esi
00433e76 and eax, ebx
00433e78 add eax, edx
00433e7a lea ecx, [esi + ecx - 1]
00433e7e push eax
00433e7f mov dword ptr [esp + 0x1c], ecx
00433e83 mov dword ptr [esp + 0x20], eax
00433e87 push ecx
00433e88 jmp 0x433e94
00433e8a mov edx, dword ptr [esp + 0x14]
00433e8e mov eax, dword ptr [esp + 0x10]
00433e92 push edx
00433e93 push eax
00433e94 mov ecx, 0x891770
00433e99 push esi
00433e9a call 0x41c670
00433e9f inc ebp
00433ea0 inc esi
00433ea1 cmp esi, 3
00433ea4 jl 0x433e60

owner_move_wire 0x41ba38..0x41ba7e
0041ba38 mov cl, byte ptr [esp + 0x1604]
0041ba3f mov al, byte ptr [esp + 0x1600]
0041ba46 mov byte ptr [esp + 1], cl
0041ba4a push 0x73
0041ba4c lea ecx, [esp + 8]
0041ba50 mov byte ptr [esp + 0x15fc], 1
0041ba58 mov byte ptr [esp + 4], al
0041ba5c call 0x4515c0
0041ba61 push 2
0041ba63 lea edx, [esp + 4]
0041ba67 push edx
0041ba68 lea ecx, [esp + 0xc]
0041ba6c call 0x451670
0041ba71 lea eax, [esp + 4]
0041ba75 push eax
0041ba76 call 0x4141e0
0041ba7b add esp, 4

pet_move_wire 0x41c6b3..0x41c720
0041c6b3 mov cl, byte ptr [esp + 0x1608]
0041c6ba movzx eax, cl
0041c6bd imul eax, eax, 0x1f8
0041c6c3 add eax, esi
0041c6c5 cmp byte ptr [eax + 0x5684], bl
0041c6cb mov dl, 1
0041c6cd mov byte ptr [esp + 0x1600], dl
0041c6d4 je 0x41c720
0041c6d6 cmp byte ptr [eax + 0x5770], dl
0041c6dc je 0x41c720
0041c6de mov dl, byte ptr [esp + 0x1610]
0041c6e5 mov byte ptr [esp + 8], cl
0041c6e9 mov cl, byte ptr [esp + 0x160c]
0041c6f0 mov byte ptr [esp + 9], cl
0041c6f4 push 0x74
0041c6f6 lea ecx, [esp + 0x10]
0041c6fa mov byte ptr [esp + 0xe], dl
0041c6fe call 0x4515c0
0041c703 push 3
0041c705 lea eax, [esp + 0xc]
0041c709 push eax
0041c70a lea ecx, [esp + 0x14]
0041c70e call 0x451670
0041c713 lea ecx, [esp + 0xc]
0041c717 push ecx
0041c718 call 0x4141e0
0041c71d add esp, 4

attack_selection 0x433f6e..0x433fa5
00433f6e mov al, byte ptr [edi + 0x34]
00433f71 test al, al
00433f73 jne 0x433f9a
00433f75 mov al, byte ptr [edi + 0x35]
00433f78 test al, al
00433f7a jne 0x433f9a
00433f7c mov al, byte ptr [edi + 0x36]
00433f7f test al, al
00433f81 jne 0x433f9a
00433f83 mov al, byte ptr [edi + 0x37]
00433f86 test al, al
00433f88 jne 0x433fa5
00433f8a mov byte ptr [edi + 0x37], 1
00433f8e mov byte ptr [edi + 0x36], 1
00433f92 mov byte ptr [edi + 0x35], 1
00433f96 mov byte ptr [edi + 0x34], 1
00433f9a mov al, byte ptr [edi + 0x37]
00433f9d test al, al
00433f9f je 0x434047

owner_attack_call 0x43403c..0x434057
0043403c push eax
0043403d mov ecx, 0x891770
00434042 call 0x41c770
00434047 push ebp
00434048 push esi
00434049 xor esi, esi
0043404b mov ebp, 0x896e60
00434050 mov al, byte ptr [edi + esi + 0x34]
00434054 test al, al
00434056 je 0x434106

pet_attack_call 0x4340f7..0x43411d
004340f7 mov eax, dword ptr [edi + 0x30]
004340fa push eax
004340fb mov ecx, 0x891770
00434100 push esi
00434101 call 0x41c860
00434106 add ebp, 0x1f8
0043410c inc esi
0043410d cmp ebp, 0x897448
00434113 jl 0x434050
00434119 pop esi
0043411a pop ebp
0043411b pop edi
0043411c ret 

owner_attack_wire 0x41c7be..0x41c824
0041c7be mov eax, dword ptr [esi + 0x2c]
0041c7c1 mov ecx, dword ptr [esi + 0x28]
0041c7c4 or al, 0x18
0041c7c6 movzx di, al
0041c7ca push 0x7a
0041c7cc mov dword ptr [esp + 0x1604], 0
0041c7d7 shl edi, 0xa
0041c7da or edi, ecx
0041c7dc lea ecx, [esp + 0x10]
0041c7e0 call 0x4515c0
0041c7e5 push edi
0041c7e6 lea ecx, [esp + 0x10]
0041c7ea call 0x4515e0
0041c7ef mov eax, dword ptr [esi + 0xd8]
0041c7f5 push eax
0041c7f6 lea ecx, [esp + 0x10]
0041c7fa call 0x451600
0041c7ff mov al, byte ptr [esi + 0xdc]
0041c805 mov byte ptr [esp + 8], al
0041c809 mov ecx, dword ptr [esp + 8]
0041c80d push ecx
0041c80e lea ecx, [esp + 0x10]
0041c812 call 0x4515c0
0041c817 lea edx, [esp + 0xc]
0041c81b push edx
0041c81c call 0x4141e0
0041c821 add esp, 4

pet_attack_wire 0x41c8a6..0x41c94b
0041c8a6 push ebx
0041c8a7 mov bl, byte ptr [esp + 0x1608]
0041c8ae movzx ecx, bl
0041c8b1 imul ecx, ecx, 0x1f8
0041c8b7 add eax, ecx
0041c8b9 mov cl, byte ptr [eax + 0x5684]
0041c8bf test cl, cl
0041c8c1 je 0x41c960
0041c8c7 cmp byte ptr [eax + 0x5770], 1
0041c8ce je 0x41c960
0041c8d4 push esi
0041c8d5 lea ecx, [esp + 0x10]
0041c8d9 call 0x451530
0041c8de mov eax, dword ptr [edi + 0x2c]
0041c8e1 mov ecx, dword ptr [edi + 0x28]
0041c8e4 movzx si, bl
0041c8e8 movzx dx, al
0041c8ec push 0x7a
0041c8ee mov dword ptr [esp + 0x1608], 0
0041c8f9 shl esi, 3
0041c8fc or esi, edx
0041c8fe shl esi, 0xa
0041c901 or esi, ecx
0041c903 lea ecx, [esp + 0x14]
0041c907 call 0x4515c0
0041c90c push esi
0041c90d lea ecx, [esp + 0x14]
0041c911 call 0x4515e0
0041c916 mov eax, dword ptr [edi + 0xd8]
0041c91c push eax
0041c91d lea ecx, [esp + 0x14]
0041c921 call 0x451600
0041c926 mov al, byte ptr [edi + 0xdc]
0041c92c mov byte ptr [esp + 0xc], al
0041c930 mov ecx, dword ptr [esp + 0xc]
0041c934 push ecx
0041c935 lea ecx, [esp + 0x14]
0041c939 call 0x4515c0
0041c93e lea edx, [esp + 0x10]
0041c942 push edx
0041c943 call 0x4141e0
0041c948 add esp, 4

item_target_flags 0x476e36..0x476e80
00476e36 xor eax, eax
00476e38 jmp 0x476e40
00476e3a lea ebx, [ebx]
00476e40 movzx ecx, al
00476e43 mov dl, byte ptr [ecx + 0xd25374]
00476e49 test dl, dl
00476e4b je 0x476e55
00476e4d inc byte ptr [esp + 0x13]
00476e51 mov byte ptr [esp + 0x14], al
00476e55 inc eax
00476e56 cmp eax, 4
00476e59 jl 0x476e40
00476e5b cmp byte ptr [esp + 0x13], 1
00476e60 jne 0x476e80
00476e62 cmp byte ptr [esp + 0x14], 4
00476e67 jae 0x476e80
00476e69 mov edx, dword ptr [esp + 0x14]
00476e6d mov ecx, dword ptr [esp + 0x18]
00476e71 push edx
00476e72 push ebx
00476e73 call 0x46ce20
00476e78 pop edi
00476e79 pop esi
00476e7a pop ebp
00476e7b pop ebx
00476e7c add esp, 0xc
00476e7f ret 

skill_resets_selection 0x476edb..0x476f33
00476edb cmp al, 2
00476edd jne 0x476fc0
00476ee3 xor eax, eax
00476ee5 movzx ecx, al
00476ee8 inc eax
00476ee9 cmp eax, 4
00476eec mov byte ptr [ecx + 0xd25374], 0
00476ef3 jl 0x476ee5
00476ef5 movzx eax, byte ptr [ebp + 0x98362]
00476efc lea edx, [eax + eax*4]
00476eff lea eax, [edi + edx*2]
00476f02 mov bl, byte ptr [eax*8 + 0x637006]
00476f09 test bl, bl
00476f0b jne 0x476f11
00476f0d mov bl, 3
00476f0f jmp 0x476f29
00476f11 movzx ecx, bl
00476f14 imul ecx, ecx, 0x1f8
00476f1a cmp byte ptr [ecx + 0x896ce8], 1
00476f21 je 0x476fc0
00476f27 dec bl
00476f29 movzx edx, bl
00476f2c mov byte ptr [edx + 0xd25374], 1

skill_stores_caster 0x476f88..0x476fc0
00476f88 movzx ax, bl
00476f8c mov byte ptr [0x19ec160], 1
00476f93 mov word ptr [0x19ec16a], ax
00476f99 mov word ptr [0x19ec168], si
00476fa0 movzx eax, byte ptr [ebp + 0x98362]
00476fa7 mov byte ptr [0x19ec162], 2
00476fae lea ecx, [eax + eax*4]
00476fb1 lea edx, [edi + ecx*2]
00476fb4 mov eax, dword ptr [edx*8 + 0x637000]
00476fbb mov dword ptr [0x19ec164], eax

skill_uses_staged_caster 0x43337c..0x4333f8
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

skill_target_classifier 0x424e90..0x424f73
00424e90 mov cl, byte ptr [0xd25374]
00424e96 push ebx
00424e97 push ebp
00424e98 mov al, 1
00424e9a push esi
00424e9b xor bl, bl
00424e9d cmp cl, al
00424e9f push edi
00424ea0 jne 0x424ea2
00424ea2 cmp byte ptr [0xd25375], al
00424ea8 jne 0x424eac
00424eaa mov bl, al
00424eac cmp byte ptr [0xd25376], al
00424eb2 jne 0x424eb6
00424eb4 mov bl, 2
00424eb6 mov cl, byte ptr [esp + 0x1c]
00424eba test cl, cl
00424ebc mov ecx, dword ptr [esp + 0x18]
00424ec0 movzx edx, byte ptr [ecx + 0x48]
00424ec4 je 0x424f95
00424eca dec edx
00424ecb je 0x424f73
00424ed1 dec edx
00424ed2 je 0x424ef1
00424ed4 dec edx
00424ed5 jne 0x425035
00424edb movzx eax, byte ptr [esp + 0x14]
00424ee0 imul eax, eax, 0xc8
00424ee6 mov al, byte ptr [eax + 0xd2cbb0]
00424eec pop edi
00424eed pop esi
00424eee pop ebp
00424eef pop ebx
00424ef0 ret 
00424ef1 cmp byte ptr [0xd25377], al
00424ef7 jne 0x424f1b
00424ef9 movzx edx, word ptr [0x548964]
00424f00 cmp dword ptr [ecx + 0x28], edx
00424f03 jne 0x424f5d
00424f05 movzx eax, byte ptr [esp + 0x14]
00424f0a imul eax, eax, 0xc8
00424f10 mov al, byte ptr [eax + 0xd2cbad]
00424f16 pop edi
00424f17 pop esi
00424f18 pop ebp
00424f19 pop ebx
00424f1a ret 
00424f1b movzx esi, word ptr [0x548964]
00424f22 mov edx, dword ptr [ecx + 0x28]
00424f25 cmp edx, esi
00424f27 jne 0x424f5d
00424f29 mov ebp, dword ptr [ecx + 0x2c]
00424f2c movzx edi, bl
00424f2f cmp edi, ebp
00424f31 jne 0x424f49
00424f33 movzx edx, byte ptr [esp + 0x14]
00424f38 imul edx, edx, 0xc8
00424f3e mov al, byte ptr [edx + 0xd2cbae]
00424f44 pop edi
00424f45 pop esi
00424f46 pop ebp
00424f47 pop ebx
00424f48 ret 
00424f49 cmp edx, esi
00424f4b jne 0x424f5d
00424f4d movzx edi, bl
00424f50 cmp edi, dword ptr [ecx + 0x2c]
00424f53 jne 0x424f05
00424f55 cmp edx, esi
00424f57 je 0x425035
00424f5d movzx ecx, byte ptr [esp + 0x14]
00424f62 imul ecx, ecx, 0xc8
00424f68 mov al, byte ptr [ecx + 0xd2cbaf]
00424f6e pop edi
00424f6f pop esi
00424f70 pop ebp
00424f71 pop ebx
00424f72 ret 

summon_select_all 0x414065..0x414075
00414065 pop esi
00414066 pop ebp
00414067 mov ecx, 0x891770
0041406c pop ebx
0041406d add esp, 0xc
00414070 jmp 0x41d2d0
