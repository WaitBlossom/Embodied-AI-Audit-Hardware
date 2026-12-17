# G42 WiFi 通信测试记录与操作卡（2026-12-14 更新 · 已按实测硬件勘误）

## 0. 硬件勘误（之前文档按 V1 / X3 Pro 写错了，以此为准）

现场照片确认：
- 控制板是 **MicroROS-V2 控制板（PCB 丝印 `YB-EET01-V2.0`）**，不是 V1（YB-EET01-V1.0）。
  - V2 主控：ESP32-S3-WROOM-1U-N4R2（4MB flash / 2MB PSRAM）。
  - V2 引脚（来自 Yahboom MicroROS-V2 文档）：
    - 左电机 M1：M1A=GPIO13，M1B=GPIO14；编码器 H1A=GPIO5，H1B=GPIO4
    - 右电机 M2：M2A=GPIO11，M2B=GPIO12；编码器 H2A=GPIO7，H2B=GPIO6
    - 舵机 S1=GPIO8，S2=GPIO16；OLED I2C1 SDA=GPIO1 SCL=GPIO2
    - IMU QMI8658B：I2C0 SDA=GPIO40，SCL=GPIO39，INT=GPIO41
    - 雷达：UART1 TX=GPIO17，RX=GPIO18
    - 图传模块：UART2 TX=GPIO36，RX=GPIO35（相机接在左侧 IO35/IO36/GND/5V 座）
    - 调试串口 UART0：GPIO43/44；USB D-/D+：GPIO19/20
    - 电池检测 GPIO3；KEY1 GPIO42；蜂鸣器 GPIO47；LED1 GPIO48；LED2 GPIO45
- 雷达型号是 **YDLIDAR T-mini Plus**（TOF，360 点/圈，6–12 Hz），不是 lab2 文档写的 EAI X3 Pro。
  - 通信参数：UART1 GPIO17(TX→雷达RX) / GPIO18(RX←雷达TX)，**230400** 8N1。
  - 协议：包 `0xAA 0x55 | CT | LSN | FSA(2) | LSA(2) | CS(2) | LSN×3B(强度1B + 距离2B LE)`；
    角度 `(FSA>>1)/64` 线性插值（T-mini 不做二级修正）；距离 `raw16 >> 2` = mm；启动命令 `{0xA5,0x60}`。
  - 之前用 115200/X3 协议在所有 TX/RX/波特率组合下都收不到字节（`rx_bytes=0`），原因就是型号/协议不对 + 雷达供电。
- **电源**：V2 官方文档要求 12V 电池（雷达供电）。只插 USB-C 时官方固件串口打印
  `startup battery too low: 3.72 V < 6.50 V, hold all other init`，会拒绝初始化。

## 1. 官方资料位置

- 用户给的 `yahboom.com/build?id=9290&cid=630` 是 V1 课程《MicroROS 控制板》的“16、WiFi联网”（只是 `wifi_sta` 基础例程）。
- 本板实际是 **MicroROS-V2**：资料来自 GitHub `YahboomTechnology/MicroROS-V2-Robot-Car`（文档）
  和其网盘 `A17_MicroROSV2_RobotCar`（`docs/v2_docs/` 下已下载 PDF；`docs/v2_docs/code_src/config_robot.py` 为官方配置脚本）。
- V2 官方固件：`firmware/MicroROS-V2-v1.1.0-complete.bin`（整包，烧到 0x0），
  配置协议为 `0xFF 0xF8 len order payload checksum`（115200，见 `scripts/config_v2_board.py`）。
- 官网下载链接（需代理）：
  - 代码/ROS 工作空间：Google Drive 文件夹 `1WgF6NHGgl4huDIPXpbExmQUG6PtAYTDg` → `mircoros_v2-1.0.1.zip`
  - ESP32 固件：文件夹 `1kVw0_RVNUBIyKwJ5fcozTTnDs7TILD__` → `MicroROS-V2-v1.1.0-complete.bin`

## 2. 当前网络与链路拓扑

| 项 | 值 |
|---|---|
| Windows WLAN | `Cool_Li`（2.4 GHz，密码 `123456li`），IP **10.197.238.59/24** |
| WSL2（NAT） | `172.21.226.90`（每次 WSL 重启确认 `hostname -I`） |
| Windows 防火墙 | 入站 UDP 只放行了 `9999`（含 Hyper-V 规则 `WSL-udp-9999`）；8090 未放行且无管理员权限加规则 |
| 相机模块 | ESP32 ROS-WiFi 相机；串口配好 `wifi_mode:2, sta_ssid:Cool_Li, sta_pd:123456li, ros2_ip:10.197.238.59, domain_id:20`；当前 sta_ip `10.197.238.131`；话题 `/espRos/esp32camera`，节点 `/espRos/Esp32Node` |
| 板子 | WiFi 连 Cool_Li，在 `10.197.238.x`（之前拿到过 `10.197.238.173`）；官方 V2 固件节点名以实际为准 |

链路（全部只走 Windows 放行的 9999）：

```
相机 10.197.238.131 ─┐
板子 10.197.238.x   ─┤→ Windows:9999 udp_relay_route.py
                       │   按来源 IP 分流：
                       │   相机 → 本机源端口 42001 → WSL:9999
                       │   其它(板子) → 本机源端口 42002 → WSL:9999
                       ▼
WSL:9999 wsl_udp_demux.py → 42001→127.0.0.1:10001 (相机 agent)
                            42002→127.0.0.1:10002 (板子 agent)
                       ▼
两个 micro_ros_agent 均 ROS_DOMAIN_ID=20
```

## 3. 固件状态与操作

### 3.1 当前板子（已烧官方 V2 固件，等待接 12V 电池）

- 已烧 `MicroROS-V2-v1.1.0-complete.bin`（Windows esptool，COM7，0x0）。
- 只插 USB 时卡在 `APP_HANDLE: startup battery too low: 3.72 V < 6.50 V, hold all other init`，
  配置窗口也不响应。**接 12V 电池并开电源开关后**，运行：
  ```
  python D:\ClaudeCode\projects\ProLab\scripts\config_v2_board.py probe COM7
  python D:\ClaudeCode\projects\ProLab\scripts\config_v2_board.py configure COM7
  ```
  configure 会写入：`WIFI_SSID=Cool_Li`、`WIFI_PASSWD=123456li`、`AGENT_IP=10.197.238.59`、
  `AGENT_PORT=9999`、`DOMAIN_ID=20`、`ROS_NAMESPACE=""`，回读验证后发 `0x22 CONFIG_DONE`。
- 官方固件还支持通过板子 UART2 配置相机 WiFi（`CAMERA_WIFI_SSID/PASSWD/AUTO_CONFIG/CONFIG_NOW`）；
  我们的相机已经单独配好，暂不需要动它。

### 3.2 自制 WiFi 固件（备用，已按 V2 + T-mini Plus 改对）

- 工程：`~/ProjectLab/s3_esp32_wifi`（已不再放在 home 根目录）。
- `main/main.c` 已改为 V2 引脚（2 电机/2 编码器）+ T-mini Plus 协议（230400、3 字节采样、`raw>>2` 距离、
  `{0xA5,0x60}` 启动命令、+180° 索引重映射），WiFi UDP agent `10.197.238.59:9999`、domain 20；
  编译通过，bin 在 `firmware/s3_esp32_wifi.bin`。
- 注意：V2 电机参数（死区/轮距/每圈脉冲）仍沿用 V1 310 电机值，驱动电机前必须重新实测；IMU 仍为占位。
- 原 V1-lab2 USB 固件备份：`backup/s2_esp32_usb_backup_4MB.bin`（4MB 整片）。

## 4. 运行脚本（均在 `D:\ClaudeCode\projects\ProLab\scripts\`）

| 脚本 | 运行位置 | 作用 |
|---|---|---|
| `udp_relay_route.py <WSL_IP> 9999 10.197.238.131 9999 42001 42002` | Windows | 9999 监听 + 按来源 IP 分流到两个固定源端口 |
| `wsl_udp_demux.py 9999 42001 42002 10001 10002` | WSL | 按源端口解复用到两个 agent |
| `start_wsl_wifi_stack.sh` | WSL | 一键重启 agents(10001/10002)+demux |
| `wifi_agents_start.sh` | WSL | 启动指定 PORTS 的 UDP agent（默认 10001 10002），域 20 |
| `wifi_check.sh [topic]` | WSL | 查监听、demux/agent 日志、domain 20 节点与话题（可选 hz） |
| `hz_check.sh` | WSL | `/odom /imu /scan` 频率与 scan 内容 |
| `cam_verify.sh` | WSL | 相机话题信息 + 20 s 收帧并存 `evidence/cam_first.jpg` |
| `config_v2_board.py` | Windows | 官方 V2 固件串口配置（probe/configure） |
| `build_wifi_fw.sh` | WSL | 编译 `~/ProjectLab/s3_esp32_wifi` |

当前 Windows 中转命令（如已停掉需重启）：
```
python D:\ClaudeCode\projects\ProLab\scripts\udp_relay_route.py 172.21.226.90 9999 10.197.238.131 9999 42001 42002
```

## 5. 已验证结果（截至 2026-12-14）

- 相机：`COM16 (CH340)` 串口配置成功，WiFi 收到 `/espRos/esp32camera` 44 帧/20 s（约 2.2 fps，best_effort）。
- 自制 V2/旧引脚固件曾通过 WiFi 在 domain 20 发布 `/odom`（约 10 Hz）、`/imu`、`/scan`、`/cmd_vel`；
  当前已改烧官方 V2 固件，待电池接上后重新配置验证。
- 雷达：板子断电/仅 USB 时 UART1 收不到字节；官方固件因电池 <6.5V 未初始化；待接 12V 电池后验证 T-mini Plus `/scan`。
