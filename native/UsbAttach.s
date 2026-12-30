@ GNU WinCE ARM entry and USBD callback. No registration or pipe acquisition.
.text
.arm
.global DllMain, USBDeviceAttach, VP2LastObservation
DllMain:
    mov r0, #1
    bx lr
USBDeviceAttach:
    ldr ip, [sp]              @ fifth argument, fAcceptControl
    cmp ip, #0
    beq decline
    mov r3, #0
    str r3, [ip]
    stmfd sp!, {r4, lr}
    ldr r4, inspect_address
    mov lr, pc
    bx r4
    ldr r4, observation_address
    str r0, [r4]
    ldmfd sp!, {r4, lr}
decline:
    mov r0, #0
    bx lr
VP2LastObservation:
    ldr r0, observation_address
    ldr r0, [r0]
    bx lr
inspect_address: .word inspect_thumb+1
observation_address: .word observation
inspect_thumb:
    .incbin "inspect.bin"
.data
observation: .word 0
