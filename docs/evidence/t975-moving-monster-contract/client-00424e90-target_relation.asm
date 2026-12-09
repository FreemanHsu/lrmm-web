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
00424f73 movzx edx, word ptr [0x548964]
00424f7a cmp dword ptr [ecx + 0x28], edx
00424f7d jne 0x424f5d
00424f7f movzx eax, byte ptr [esp + 0x14]
00424f84 imul eax, eax, 0xc8
00424f8a mov al, byte ptr [eax + 0xd2cbac]
00424f90 pop edi
00424f91 pop esi
00424f92 pop ebp
00424f93 pop ebx
00424f94 ret 
00424f95 dec edx
00424f96 je 0x42503a
00424f9c dec edx
00424f9d je 0x424fbc
00424f9f dec edx
00424fa0 jne 0x425035
00424fa6 movzx edx, byte ptr [esp + 0x14]
00424fab imul edx, edx, 0xc8
00424fb1 mov al, byte ptr [edx + 0xd2cbb5]
00424fb7 pop edi
00424fb8 pop esi
00424fb9 pop ebp
00424fba pop ebx
00424fbb ret 
00424fbc cmp byte ptr [0xd25377], al
00424fc2 jne 0x424fe6
00424fc4 movzx eax, word ptr [0x548964]
00424fcb cmp dword ptr [ecx + 0x28], eax
00424fce jne 0x425024
00424fd0 movzx ecx, byte ptr [esp + 0x14]
00424fd5 imul ecx, ecx, 0xc8
00424fdb mov al, byte ptr [ecx + 0xd2cbb2]
00424fe1 pop edi
00424fe2 pop esi
00424fe3 pop ebp
00424fe4 pop ebx
00424fe5 ret 
00424fe6 movzx esi, word ptr [0x548964]
00424fed mov edx, dword ptr [ecx + 0x28]
00424ff0 cmp edx, esi
00424ff2 jne 0x425024
00424ff4 mov ebp, dword ptr [ecx + 0x2c]
00424ff7 movzx edi, bl
00424ffa cmp edi, ebp
00424ffc jne 0x425014
00424ffe movzx eax, byte ptr [esp + 0x14]
00425003 imul eax, eax, 0xc8
00425009 mov al, byte ptr [eax + 0xd2cbb3]
0042500f pop edi
00425010 pop esi
00425011 pop ebp
00425012 pop ebx
00425013 ret 
00425014 cmp edx, esi
00425016 jne 0x425024
00425018 movzx edi, bl
0042501b cmp edi, dword ptr [ecx + 0x2c]
0042501e jne 0x424fd0
00425020 cmp edx, esi
00425022 je 0x425035
00425024 movzx edx, byte ptr [esp + 0x14]
00425029 imul edx, edx, 0xc8
0042502f mov al, byte ptr [edx + 0xd2cbb4]
00425035 pop edi
00425036 pop esi
00425037 pop ebp
00425038 pop ebx
00425039 ret 
0042503a movzx eax, word ptr [0x548964]
00425041 cmp dword ptr [ecx + 0x28], eax
00425044 jne 0x425024
00425046 movzx ecx, byte ptr [esp + 0x14]
0042504b imul ecx, ecx, 0xc8
00425051 mov al, byte ptr [ecx + 0xd2cbb1]
00425057 pop edi
00425058 pop esi
00425059 pop ebp
0042505a pop ebx
0042505b ret 
