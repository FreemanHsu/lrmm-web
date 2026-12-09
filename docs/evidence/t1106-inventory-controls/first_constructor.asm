004afb10 mov edx, ecx
004afb12 push ebx
004afb13 xor ebx, ebx
004afb15 mov dword ptr [edx], 0x51e0c8
004afb1b mov dword ptr [edx + 4], ebx
004afb1e mov dword ptr [edx + 0xc], ebx
004afb21 mov dword ptr [edx + 0x10], ebx
004afb24 push esi
004afb25 or esi, 0xffffffff
004afb28 mov dword ptr [edx + 8], esi
004afb2b mov dword ptr [edx + 0x14], ebx
004afb2e mov dword ptr [edx + 0x18], esi
004afb31 mov dword ptr [edx + 0x1c], ebx
004afb34 mov dword ptr [edx + 0x20], ebx
004afb37 push edi
004afb38 xor eax, eax
004afb3a mov dword ptr [edx + 0x54], esi
004afb3d mov dword ptr [edx + 0x58], ebx
004afb40 mov dword ptr [edx + 0x5c], ebx
004afb43 mov dword ptr [edx + 0x60], ebx
004afb46 mov byte ptr [edx + 0x69], bl
004afb49 mov dword ptr [edx + 0x6c], esi
004afb4c mov ecx, 0x80
004afb51 lea edi, [edx + 0x74]
004afb54 mov dword ptr [edx + 0x70], 0xff000001
004afb5b rep stosd dword ptr es:[edi], eax
004afb5d pop edi
004afb5e mov dword ptr [edx + 0x64], esi
004afb61 pop esi
004afb62 mov byte ptr [edx + 0x68], bl
004afb65 mov eax, edx
004afb67 pop ebx
004afb68 ret 
