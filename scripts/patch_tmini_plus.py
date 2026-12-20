#!/usr/bin/env python3
"""把 s3_esp32_wifi/main/main.c 的雷达驱动从 X3 Pro 改回 T-mini Plus。

运行（WSL）： python3 /mnt/d/ClaudeCode/projects/ProLab/scripts/patch_tmini_plus.py

依据 docs/v2_docs/read_lidar_v2.pdf.txt：
  - UART1 TX=GPIO17 / RX=GPIO18，230400 8N1
  - 启动命令 {0xA5, 0x60}，不发命令雷达不输出（这是之前 rx_bytes=0 的直接原因）
  - 包：AA 55 | CT | LSN | FSA(2) | LSA(2) | CS(2) | LSN x 3B(强度1B + 距离raw16 LE2B)
  - 角度 = (FSA>>1)/64 线性插值；距离mm = raw16>>2；不做二级角度修正
  - CS = 0x55AA ^ (CT|LSN<<8) ^ FSA ^ LSA ^ XOR_i(intensity ^ raw16)
"""
import os
import re

p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p, encoding='utf-8').read()

if 'T-mini Plus' in t and 'LIDAR_BAUD          230400' in t and 's_lidar_start_cmd' in t:
    print('already patched for T-mini Plus')
    raise SystemExit(0)

# 1) 头注释
t = t.replace(
    ' *   - 雷达接口 UART1: TX=GPIO17 -> 雷达 M_CTR（空闲高电平=默认6Hz，X3 Pro 无RX）, RX=GPIO18 <- 雷达 TX, 115200 8N1\n'
    ' *   - 图传模块接口 UART2: TX=GPIO36, RX=GPIO35（本固件未用）\n'
    ' *   - 雷达型号 YDLIDAR X3 Pro（三角雷达，4 针: VCC/TX/GND/M_CTR，TX 单向 115200 8N1，上电即连续输出）\n',
    ' *   - 雷达接口 UART1: TX=GPIO17 -> 雷达 RX, RX=GPIO18 <- 雷达 TX, 230400 8N1\n'
    ' *   - 图传模块接口 UART2: TX=GPIO36, RX=GPIO35（本固件未用）\n'
    ' *   - 雷达型号 YDLIDAR T-mini Plus（TOF，UART 230400 8N1，需先发启动命令 {0xA5,0x60}）\n',
    1)

# 2) 宏定义 + 注释块
new_defs = '''/* ==================== YDLIDAR T-mini Plus 雷达（UART1 GPIO17/18, 230400 8N1） ====================
 * 实机为 YDLIDAR T-mini Plus（V2 文档 read_lidar_v2 / pub_lidar_v2 / lidar_intro_v2）：
 *   接口：UART1 TX=GPIO17 -> 雷达 RX，RX=GPIO18 <- 雷达 TX，230400 8N1
 *   启动命令：{0xA5, 0x60}（不发启动命令雷达不转、不输出，rx_bytes 一直为 0）
 * 包格式：AA 55 | CT | LSN | FSA(2) | LSA(2) | CS(2) | LSN x 3B（强度1B + 距离raw16 LE 2B）
 *   角度(deg) = (FSA>>1)/64 线性插值到 LSA；T-mini Plus 不做二级角度修正
 *   距离(mm)  = raw16 >> 2
 *   CS = 0x55AA ^ ((LSN<<8)|CT) ^ FSA ^ LSA ^ XOR_i(intensity ^ raw16)
 *   CT bit0 = 1 表示一圈的结束包（zero point）
 */
#define LIDAR_UART_NUM      UART_NUM_1
#define LIDAR_TX_GPIO       17
#define LIDAR_RX_GPIO       18
#define LIDAR_BAUD          230400
#define LIDAR_BINS          361          /* [-pi, pi], 1 deg */
#define LIDAR_MAX_LSN       120          /* 3 bytes/sample */
'''
pat = re.compile(r'/\* =+ YDLIDAR X3 Pro 雷达.*?(?=static float g_lidar_bins\[LIDAR_BINS\];)', re.S)
assert pat.search(t), 'defs block not found'
t = pat.sub(new_defs + '\n', t, count=1)

# 3) 强度缓存数组
t = t.replace(
    'static float g_lidar_bins[LIDAR_BINS];\nstatic float g_lidar_ready[LIDAR_BINS];\n',
    'static float g_lidar_bins[LIDAR_BINS];\nstatic float g_lidar_ready[LIDAR_BINS];\n'
    'static float g_lidar_ibins[LIDAR_BINS];\nstatic float g_lidar_iready[LIDAR_BINS];\n',
    1)

# 4) lidar_handle_packet
new_handle = '''static void lidar_handle_packet(const uint8_t *pkt, int count)
{
    uint16_t fsa = (uint16_t)pkt[4] | ((uint16_t)pkt[5] << 8);
    uint16_t lsa = (uint16_t)pkt[6] | ((uint16_t)pkt[7] << 8);
    float sa = (float)(fsa >> 1) / 64.0f;
    float ea = (float)(lsa >> 1) / 64.0f;
    if (ea < sa) ea += 360.0f;
    float step = (count > 1) ? fabsf(ea - sa) / (float)(count - 1) : 0.0f;
    bool zero = (pkt[2] & 0x01) != 0;

    for (int i = 0; i < count; i++) {
        uint8_t intensity = pkt[10 + 3*i];
        uint16_t raw = (uint16_t)pkt[11 + 3*i] | ((uint16_t)pkt[12 + 3*i] << 8);
        uint16_t dist_mm = (uint16_t)(raw >> 2);
        float range_m = (float)dist_mm / 1000.0f;
        if (range_m < 0.05f || range_m > 12.0f) continue;

        float a = sa + step * (float)i;
        if (a >= 360.0f) a -= 360.0f;
        if (a < 0.0f) a += 360.0f;

        /* 与 V2 文档一致：+180° 索引重映射，0° 对应车头正前方 */
        int deg = (int)ceilf(a);
        if (deg >= 360) deg -= 360;
        int idx = (deg > 180) ? (deg - 180) : (deg + 180);
        if (idx < 0) idx = 0;
        if (idx >= LIDAR_BINS) idx = LIDAR_BINS - 1;
        g_lidar_bins[idx] = range_m;
        g_lidar_ibins[idx] = (float)intensity;
    }

    if (zero) {
        taskENTER_CRITICAL(&g_lidar_mux);
        memcpy(g_lidar_ready, g_lidar_bins, sizeof(g_lidar_ready));
        memcpy(g_lidar_iready, g_lidar_ibins, sizeof(g_lidar_iready));
        memset(g_lidar_bins, 0, sizeof(g_lidar_bins));
        memset(g_lidar_ibins, 0, sizeof(g_lidar_ibins));
        g_lidar_have_scan = true;
        taskEXIT_CRITICAL(&g_lidar_mux);
    }
    g_lidar_ok_pkts++;
}

'''
pat = re.compile(r'static void lidar_handle_packet\(const uint8_t \*pkt, int count\)\n\{.*?\n\}\n\n(?=static void lidar_task)', re.S)
assert pat.search(t), 'lidar_handle_packet not found'
t = pat.sub(lambda m: new_handle, t, count=1)

# 5) lidar_task
new_task = '''static const uint8_t s_lidar_start_cmd[2] = {0xA5, 0x60};

static void lidar_send_start(void)
{
    uart_write_bytes(LIDAR_UART_NUM, (const char *)s_lidar_start_cmd, sizeof(s_lidar_start_cmd));
}

static void lidar_task(void *arg)
{
    (void)arg;
    uint8_t hdr[10];
    static uint8_t pkt[10 + LIDAR_MAX_LSN * 3];
    enum { ST_H0, ST_H1, ST_HDR, ST_PAYLOAD } st = ST_H0;
    int hpos = 0, payload_len = 0, ppos = 0;
    uint8_t chunk[256];
    uint32_t last_log = 0;
    uint32_t last_start = 0;

    lidar_uart_init();
    /* T-mini Plus 必须收到启动命令 {0xA5,0x60} 才开始扫描输出 */
    lidar_send_start();
    last_start = xTaskGetTickCount();
    vTaskDelay(pdMS_TO_TICKS(1000));

    while (true) {
        int n = uart_read_bytes(LIDAR_UART_NUM, chunk, sizeof(chunk), pdMS_TO_TICKS(50));
        uint32_t now_tick = xTaskGetTickCount();
        if (n <= 0) {
            /* 2 秒内一个字节都没收到：重发启动命令（雷达上电比板子晚/命令丢失时可自愈） */
            if ((now_tick - last_start) > pdMS_TO_TICKS(2000)) {
                last_start = now_tick;
                lidar_send_start();
            }
            if ((now_tick - last_log) > pdMS_TO_TICKS(5000)) {
                last_log = now_tick;
                ESP_LOGI(TAG, "lidar status: rx_bytes=%lu ok_pkts=%lu cs_err=%lu",
                         (unsigned long)g_lidar_rx_bytes,
                         (unsigned long)g_lidar_ok_pkts,
                         (unsigned long)g_lidar_cs_err);
            }
            continue;
        }
        g_lidar_rx_bytes += (uint32_t)n;

        for (int k = 0; k < n; k++) {
            uint8_t c = chunk[k];
            if (st == ST_H0) {
                if (c == 0xAA) st = ST_H1;
            } else if (st == ST_H1) {
                if (c == 0x55) { hdr[0] = 0xAA; hdr[1] = 0x55; hpos = 2; st = ST_HDR; }
                else if (c != 0xAA) st = ST_H0;
            } else if (st == ST_HDR) {
                hdr[hpos++] = c;
                if (hpos == 10) {
                    int cnt = hdr[3];
                    if (cnt <= 0 || cnt > LIDAR_MAX_LSN) { st = ST_H0; continue; }
                    memcpy(pkt, hdr, 10);
                    payload_len = cnt * 3;
                    ppos = 0;
                    st = ST_PAYLOAD;
                }
            } else {
                pkt[10 + ppos++] = c;
                if (ppos == payload_len) {
                    int cnt = hdr[3];
                    uint16_t cs = 0x55AA;
                    cs ^= (uint16_t)(pkt[2] | (pkt[3] << 8));   /* CT | LSN<<8 */
                    cs ^= (uint16_t)(pkt[4] | (pkt[5] << 8));   /* FSA */
                    cs ^= (uint16_t)(pkt[6] | (pkt[7] << 8));   /* LSA */
                    for (int i = 0; i < cnt; i++) {
                        cs ^= (uint16_t)pkt[10 + 3*i];
                        cs ^= (uint16_t)(pkt[11 + 3*i] | (pkt[12 + 3*i] << 8));
                    }
                    uint16_t ocs = (uint16_t)(pkt[8] | (pkt[9] << 8));
                    if (cs == ocs) lidar_handle_packet(pkt, cnt);
                    else g_lidar_cs_err++;
                    st = ST_H0;
                }
            }
        }
    }
}

'''
pat = re.compile(r'static void lidar_task\(void \*arg\)\n\{.*?\n\}\n\n(?=/\* ==================== micro-ROS)', re.S)
assert pat.search(t), 'lidar_task not found'
t = pat.sub(lambda m: new_task, t, count=1)

# 6) scan_timer 同步拷强度
old = ('        memcpy(g_scan_ranges, g_lidar_ready, sizeof(g_scan_ranges));\n'
       '        g_lidar_have_scan = false;\n')
assert old in t
t = t.replace(old,
              '        memcpy(g_scan_ranges, g_lidar_ready, sizeof(g_scan_ranges));\n'
              '        memcpy(g_scan_intensities, g_lidar_iready, sizeof(g_scan_intensities));\n'
              '        g_lidar_have_scan = false;\n', 1)

# 7) app_main 日志/注释
t = t.replace('s3_esp32_wifi V2 (WiFi UDP + X3 Pro lidar) 启动',
              's3_esp32_wifi V2 (WiFi UDP + T-mini Plus lidar) 启动', 1)
t = t.replace('/* X3 Pro 雷达任务（UART1 GPIO17/18, 115200） */',
              '/* T-mini Plus 雷达任务（UART1 GPIO17/18, 230400） */', 1)

open(p, 'w', encoding='utf-8').write(t)
print('patched ->', p)
