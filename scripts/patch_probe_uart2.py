#!/usr/bin/env python3
"""聚焦探测：GPIO36/35（UART2）上到底是不是 T-mini Plus。
替换 lidar_probe_matrix 为：
  1) GPIO36(TX35 RX36) @230400 被动听 1s（不发命令）
  2) 发 {A5 60} 后听 4s，打印总字节、前 32 字节 hex、AA55 包头计数
  3) @115200 被动听 1s
运行（WSL）： python3 /mnt/d/ClaudeCode/projects/ProLab/scripts/patch_probe_uart2.py
"""
import os, re

p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p, encoding='utf-8').read()
if 'PROBE2' in t:
    print('already probe2'); raise SystemExit(0)

newfn = '''static void lidar_probe_matrix(void)
{
    /* PROBE2: 聚焦 GPIO36/GPIO35 */
    uint8_t buf[1024];
    static const uint8_t start_cmd[2] = {0xA5, 0x60};
    struct { const char *name; int tx; int rx; int baud; bool send; } steps[] = {
        {"passive RX36 @230400",       35, 36, 230400, false},
        {"start+listen RX36 @230400",  35, 36, 230400, true},
        {"passive RX36 @115200",       35, 36, 115200, false},
        {"start+listen RX36 @115200",  35, 36, 115200, true},
    };
    for (unsigned i = 0; i < sizeof(steps)/sizeof(steps[0]); i++) {
        uart_config_t c = {
            .baud_rate = steps[i].baud, .data_bits = UART_DATA_8_BITS,
            .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
            .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
        };
        uart_driver_install(UART_NUM_2, 4096, 0, 0, NULL, 0);
        uart_param_config(UART_NUM_2, &c);
        uart_set_pin(UART_NUM_2, steps[i].tx, steps[i].rx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
        if (steps[i].send) {
            uart_write_bytes(UART_NUM_2, (const char *)start_cmd, 2);
            uart_wait_tx_done(UART_NUM_2, pdMS_TO_TICKS(50));
        }
        uint32_t dur = (steps[i].send) ? 4000 : 1000;
        uint8_t first[32] = {0}; int nf = 0, total = 0, aa55 = 0, prev = 0;
        TickType_t t0 = xTaskGetTickCount();
        while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(dur)) {
            int n = uart_read_bytes(UART_NUM_2, buf, sizeof(buf), pdMS_TO_TICKS(50));
            for (int k = 0; k < n; k++) {
                uint8_t b = buf[k];
                if (nf < 32) first[nf++] = b;
                if (prev == 0xAA && b == 0x55) aa55++;
                prev = b;
            }
            if (n > 0) total += n;
        }
        char hex[3*32+1]; int hp = 0;
        for (int k = 0; k < nf; k++) hp += snprintf(hex + hp, sizeof(hex) - hp, "%02X ", first[k]);
        hex[hp] = 0;
        ESP_LOGW(TAG, "PROBE2 %s: bytes=%d aa55=%d first32=%s", steps[i].name, total, aa55, hex);
        uart_driver_delete(UART_NUM_2);
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}

'''
pat = re.compile(r'static void lidar_probe_matrix\(void\)\n\{.*?\n\}\n\n(?=static void lidar_diag)', re.S)
assert pat.search(t), 'matrix not found'
t = pat.sub(lambda m: newfn, t, count=1)
open(p, 'w', encoding='utf-8').write(t)
print('probe2 patched')
