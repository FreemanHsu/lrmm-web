# T882离线独立复核

原5产物及manifest原样归档，root两个结果复跑逐字节相等。脚本以var/<task>/定位仓库，复跑请从本目录复制两个.py到新的var/t882-replay/，先mkdir，再运行python3 -B var/t882-replay/check_session_bc33_and_capture.py与python3 -B var/t882-replay/repro_driver_bc33.py --expect-fixed。脚本固定离线harness，无账号/网络。旧driver_bc33_result保留原误判，不以修正期望覆盖。
