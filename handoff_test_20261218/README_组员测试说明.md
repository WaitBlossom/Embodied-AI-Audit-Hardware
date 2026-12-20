# G42 雷达 UART 排查测试包（2026-12-18）

> 目标：核实 YDLIDAR X3 Pro 雷达与 Yahboom 主控板（ESP32-S3）之间的 UART 物理链路，
> 先让板子 GPIO18 收到雷达原始字节，再谈协议解析和 `/scan`。

---

## 0. 一句话现状

| 项 | 状态 |
|---|---|
| 雷达型号 | **YDLIDAR X3 Pro**（`docs/雷达接口.png` + 实测帧），**不是 T-mini Plus** |
| 雷达通信参数 | **115200 8N1**，上电/转动即自动连续输出，**无启动命令、无 RX 针** |
| 雷达本体是否正常 | ✅ 正常。PC 经串口转接板直读：4 s 收到 36852 字节 / 454 个 `AA 55` 帧，XOR 校验 454/454 通过，≈4035 点/秒（规格 4000Hz） |
| 主控板 UART1 软件/外设 | ✅ 正常。内部回环 GPIO17→GPIO18 收到 `55 AA 12 34`；ISR + ring buffer 机制正常 |
| 主控板接雷达收字节 | ❌ 仍是 `rx_bytes=0`（115200/230400、正接/反接全 0） |
| 丢失点 | **雷达 TX → 雷达端排线 → 对接头 → 板子端排线 → 板子雷达座 → GPIO18** 这段物理链路（线序 / 接触） |
| 当前板子上固件 | `firmware/uart1_raw_diag.bin` v2：UART1 **只开 RX=GPIO18**；原 TX 引脚 **GPIO17 改 LEDC PWM** 驱动雷达 M_CTR（10 kHz、37% ≈ 6 Hz） |

---

## 1. 硬件接线（关键！）

### 1.1 雷达端 4 针定义（`docs/雷达接口.png`，X3 datasheet 图 2）

物理针位（图从左到右）：`M_CTR | GND | Tx | VCC`

| 针 | 信号 | 方向 | 说明 |
|---|---|---|---|
| VCC | 5V 电源 | 输入 | 4.8~5.2V，工作 350~500mA（峰值需求 1A 电源能力） |
| Tx | 数据输出 | 雷达输出 | 3.3V TTL，115200 8N1 连续输出 |
| GND | 地 | — | 与主控共地 |
| M_CTR | 电机控制 | 雷达输入 | 恒低=停转；恒高/悬空=默认 6Hz 转；10kHz/3.3Vpp PWM=调速（占空比越大越快）。雷达内部有 4.7k 上拉到 3.3V，所以**不接也会转** |

> ⚠️ M_CTR 不能给 5V，逻辑是 3.3V。5V 也绝对不能接到 GPIO。

### 1.2 串口转接板丝印（用于反推雷达排线针位）

转接板排针丝印顺序：`5V | RX | TX | GND | M_CTR`，其中 **`TX` 针空着**，实际插 4 根：
`5V`、`RX`、`GND`、`M_CTR`。
转接板丝印是"转接板侧命名"：接在 `RX` 位的那根线 = **雷达 Tx**（数据）；接 `TX` 位的 = 雷达 RX（X3 Pro 没有，所以空着）。

### 1.3 板子端排线颜色 → 应接到雷达端

板子端排线（插主控板雷达口那根）：红=5V，黑=GND，黄=UART1_TX(GPIO17)，绿=UART1_RX(GPIO18)。

| 板子端颜色 | 板子端信号 | GPIO | 应对接到雷达信号 | 雷达物理针位 |
|---|---|---|---|---|
| 红 | 5V | 5V 电源 | VCC | 第 4 针（最右） |
| 绿 | RX | **GPIO18** | **Tx（数据）** | 第 3 针 |
| 黑 | GND | GND | GND | 第 2 针 |
| 黄 | TX | **GPIO17**（现作 PWM 输出） | **M_CTR** | 第 1 针（最左） |

**排查重点**：焊两个排线对接头时，确认**绿线确实通到雷达 Tx 那根**（现在最可能就是这里错位）。雷达端排线上没有颜色区分（4 根全黑），**必须断电用万用表通断档逐芯量**，不要凭插头朝向/外观推断。

---

## 2. 测试 A：PC 直读雷达（先确认雷达+线束本体正常）

**接法（先断电）**：雷达 4 芯排线 → 转接板（占 `5V / RX / GND / M_CTR`，`TX` 空）→ 转接板 Type-C **数据线** → 电脑 USB 口。
**不要**插板子的 5V OUT；不要同时连板子。

```bat
:: 在 Windows 命令提示符 / PowerShell 里，本目录下运行
python scripts\lidar_usb_raw_check.py
:: 若自动选择端口不对，可手动指定（端口号看设备管理器）：
python scripts\lidar_usb_raw_check.py COM8 115200 15
```

**期望结果**（115200 8N1）：
- `rx_bytes` ≈ 9000 /秒（12 秒约 10 万字节）
- `aa55_frames` > 0（4 秒约 450 个）
- 开头任意，随后会出现 `AA 55 ...` 帧结构

**若 0 字节**：
- 转接板没有供电给雷达 / USB 线只能供电不能传数据，换一根数据线；
- 电脑 USB 供电不足（X3 Pro 工作电流 350~500mA），换带供电的 USB Hub；
- 雷达排线在转接板上没插对针（对照 5V/RX/GND/M_CTR）。

> 补充：主控板 UART1 内部回环已验证正常，软件不是问题；**115200/230400 两档都试过，板子侧均为 0 字节**。

---

## 3. 测试 B：主控板直读雷达（修好线序后）

1. **断电**，按第 1.3 节接线（重点：绿→Tx，黄→M_CTR，红→VCC，黑→GND）。
2. 上电。雷达应约 6Hz 转动（GPIO17 PWM 37%）。
3. 板子 Type-C 连电脑，设备管理器确认 COM 口（CP210x）。
4. 板子已是 v2 诊断固件时直接跳到第 5 步；否则先烧录（需要 `pip install esptool pyserial`）：

```bat
python -m esptool --chip esp32s3 --port COM7 --baud 460800 write_flash ^
    0x0 firmware\bootloader.bin ^
    0x8000 firmware\partition-table.bin ^
    0x10000 firmware\uart1_raw_diag.bin
```

（COM7 替换为实际端口）

5. 115200 打开串口日志（或 `python scripts\serial_log.py COM7 115200 test_log.txt`）：

```
W (293) UART1_DIAG: M_CTR PWM GPIO17: 10000 Hz, duty=37% (10-bit=378/1023) -> 0 (ESP_OK)
W (293) UART1_DIAG: uart_param_config(UART1, 115200 8N1) -> 0 (ESP_OK)
W (303) UART1_DIAG: uart_set_pin(UART1, TX=NONE, RX=GPIO18) -> 0 (ESP_OK)
W (303) UART1_DIAG: uart_driver_install(UART1, rx_buf=2048, tx_buf=0) -> 0 (ESP_OK)
W (313) UART1_DIAG: READY: UART1 RX only = GPIO18 115200 8N1; M_CTR = GPIO17 PWM 10000Hz 37%; no TX, single reader task
```

6. **判读**：
   - `UART1 RX len=... total=...: AA 55 ...` 出现，且每秒 `rx_bytes` 持续增长 → **物理链路通了** ✅
     → 进入下一步：把 `s3_esp32_wifi` 主固件恢复为 X3 Pro 115200 解析 + 同样的 "UART1 只开 RX GPIO18 + GPIO17 PWM M_CTR" 结构，然后验证 `/scan`。
   - 仍然 `rx_bytes=0`：
     - 断电，用万用表通断档逐芯量对接头：**板子端绿 ↔ 雷达端 Tx（转接板 RX 位那根）** 是否导通；黄 ↔ M_CTR；
     - 确认板子雷达座焊点/排线插头接触良好（可换一根排线/直接端子对插试）；
     - 也可把板子雷达口的绿/黄线临时接到转接板 PC 直读，确认"板子端线束"本身通不通。

---

## 4. 排查参数速查（别再用错）

| 参数 | 值 | 说明 |
|---|---|---|
| 波特率 | **115200** | 8 数据位，无校验，1 停止位；**不要用 230400**（那是 T-mini Plus） |
| 启动命令 | **无** | X3 Pro 无 RX 针、无命令通道；发任何命令都没意义 |
| TX/RX 方向 | 主控 RX=GPIO18 ← 雷达 Tx；主控 GPIO17 → M_CTR | 不是交叉串口关系！GPIO17 接的是电机控制 |
| 电机控制 | GPIO17 LEDC PWM 10 kHz、37% ≈ 6 Hz | 100% ≈ 恒高（默认 6Hz）；0% = 停转；悬空也会 6Hz 转 |
| 雷达帧 | `AA 55 CT LSN FSA(2) LSA(2) CS(2) + LSN×2B` | 角度 `(FSA>>1)/64`°，距离 `raw16/4` mm |
| 校验 | `CS = 0x55AA ^ (CT\|LSN<<8) ^ FSA ^ LSA ^ XOR(raw16_i)` | 实测 454/454 全部通过 |

---

## 5. 测试包文件清单

```
handoff_test_20261218/
├─ README_组员测试说明.md          ← 本文件
├─ docs/
│   └─ 雷达接口.png                  X3 物理接口图（M_CTR / GND / Tx / VCC）
├─ firmware/
│   ├─ bootloader.bin               烧 0x0
│   ├─ partition-table.bin          烧 0x8000
│   └─ uart1_raw_diag.bin           烧 0x10000  ← v2 诊断固件（RX-only + M_CTR PWM）
├─ scripts/
│   ├─ lidar_usb_raw_check.py       测试 A：PC 直读雷达
│   └─ serial_log.py                测试 B：自动重连的串口日志记录
└─ source/
    └─ uart1_raw_diag_main.c        诊断固件源码（参考 / 复现）
```

完整现场证据在 `D:\ClaudeCode\projects\ProLab\evidence\`，重点：
- `raw_COM7_115200.bin`：转接板直读雷达的 4 秒原始字节（36852 B，454 帧全部校验通过）
- `serial_20261218_diag_pwm.log` / `serial_20261218_diag_pwm_live.log`：板子 v2 诊断固件串口日志（`rx_bytes=0`）
- `serial_20261218_uart1_diag.log`：115200 原始监听日志
- `lidar_usb_raw_check.log`：PC 直读脚本输出
- `flash_20261218_diag_pwm.log`：v2 诊断固件烧录日志

排查任务书原件：`..\YDLIDAR X3 Pro 接入 Yahboom YB-FT101-U1.0：UART 无数据故障排查任务书.md`

---

## 6. 遗留问题（链路通了之后再做）

1. **主固件 `s3_esp32_wifi` 尚未最终定型**：当前工作区 `main.c` 是排查过程的中间态（含 T-mini/探测补丁），需要：
   - 恢复 X3 Pro 协议解析（`git show HEAD:s3_esp32_wifi/main/main.c` 就是 X3 Pro 115200 版本）
   - 按诊断固件的做法改成：UART1 只分配 RX=GPIO18（TX 不占）+ GPIO17 LEDC PWM M_CTR
   - 编译烧录后验证 `/scan` 话题
2. 雷达 5V 供电带载：雷达在转时实测雷达端 VCC–GND 电压（应在 4.8~5.2V，不能明显跌落）。
3. WiFi 之前出现关联 AP 后约 3 秒掉线（`state: run -> init (0xf00)`），与雷达无关，待单独排查。
4. 角度/朝向：X3 Pro 的 +180° 重映射和倒装朝向需在 RViz 里核对。

---

## 7. 安全提醒

- **任何接线/换线之前先断电**（板子电源开关 OFF、拔电池、拔 Type-C）。
- 禁止带电用万用表通断档；5V 不要接到 ESP32 GPIO；不要短接未知针脚。
- 不要在未确认针脚映射前尝试交换电源线。
