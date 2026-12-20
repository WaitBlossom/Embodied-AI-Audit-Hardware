#!/usr/bin/env python3
"""探测 5：排除 115200（X3/X3 Pro 自动输出型）可能。被动听，不发命令。
  - UART1 TX17/RX18 @115200 被动听 8s
  - UART1 TX18/RX17 @115200 被动听 8s
  - UART1 TX17/RX18 @115200 发 {A5 60} 听 8s（以防命令波特率也不对）
"""
import os, re

p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p, encoding='utf-8').read()
if 'PROBE5' in t:
    print('already probe5'); raise SystemExit(0)

newfn = r'''static void lidar_uart_cfg(uart_port_t port, int tx, int rx, int baud)
{
    uart_config_t c = {
        .baud_rate = baud, .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
    };
    uart_driver_install(port, 4096, 0, 0, NULL, 0);
    uart_param_config(port, &c);
    esp_err_t e = uart_set_pin(port, tx, rx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
    ESP_LOGW(TAG, "PROBE5 cfg port=%d tx=%d rx=%d baud=%d set_pin=%d", (int)port, tx, rx, baud, (int)e);
}

static void lidar_probe_matrix(void)
{
    /* PROBE5: 115200 排除测试 */
    uint8_t buf[1024];
    static const uint8_t start_cmd[2] = {0xA5, 0x60};
    struct { const char *tag; int tx; int rx; int baud; bool send; int dur_ms; } steps[] = {
        {"115200 nl passive", 17, 18, 115200, false, 8000},
        {"115200 sw passive", 18, 17, 115200, false, 8000},
        {"115200 nl +start",  17, 18, 115200, true,  8000},
    };
    for (unsigned i = 0; i < sizeof(steps)/sizeof(steps[0]); i++) {
        lidar_uart_cfg(UART_NUM_1, steps[i].tx, steps[i].rx, steps[i].baud);
        int total = 0, aa55 = 0, prev = 0;
        uint8_t first[16] = {0}; int nf = 0;
        TickType_t t0 = xTaskGetTickCount();
        TickType_t last_send = 0;
        while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(steps[i].dur_ms)) {
            if (steps[i].send && (xTaskGetTickCount() - last_send) > pdMS_TO_TICKS(500)) {
                last_send = xTaskGetTickCount();
                uart_write_bytes(UART_NUM_1, (const char *)start_cmd, 2);
            }
            int n = uart_read_bytes(UART_NUM_1, buf, sizeof(buf), pdMS_TO_TICKS(20));
            for (int k = 0; k < n; k++) {
                uint8_t b = buf[k];
                if (nf < 16) first[nf++] = b;
                if (prev == 0xAA && b == 0x55) aa55++;
                prev = b;
            }
            if (n > 0) total += n;
        }
        ESP_LOGW(TAG, "PROBE5 %s: bytes=%d aa55=%d first16=%02X %02X %02X %02X %02X %02X %02X %02X",
                 steps[i].tag, total, aa55, first[0], first[1], first[2], first[3],
                 first[4], first[5], first[6], first[7]);
        uart_driver_delete(UART_NUM_1);
        vTaskDelay(pdMS_TO_TICKS(80));
    }
}

'''
# 用 PROBE4/PROBE5 的函数结构匹配：lidar_uart_cfg 到最后 lidar_diag 之前
pat = re.compile(r'static void lidar_uart_cfg\(uart_port_t port, int tx, int rx, int baud\)\n\{.*?\n\}\n\nstatic void lidar_probe_matrix\(void\)\n\{.*?\n\}\n\n(?=static void lidar_diag)', re.S)
assert pat.search(t), 'probe4 block not found'
t = pat.sub(lambda m: newfn, t, count=1)
open(p, 'w', encoding='utf-8').write(t)
print('probe5 patched')
