#!/usr/bin/env python3
"""一次性雷达接线/方向探测矩阵：在 lidar_task 启动时依次尝试几种 UART 配置，
打印每种配置收到的字节数，用来判断雷达 TX/RX 接在哪组脚、是否反接。
运行（WSL）： python3 /mnt/d/ClaudeCode/projects/ProLab/scripts/patch_lidar_matrix.py
"""
import os

p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p, encoding='utf-8').read()
if 'lidar_probe_matrix' in t:
    print('already has matrix'); raise SystemExit(0)

code = '''static void lidar_probe_matrix(void)
{
    static const struct { const char *name; uart_port_t port; int tx; int rx; int baud; bool send_start; } cfgs[] = {
        {"UART1 TX17 RX18 @230400 +start", UART_NUM_1, 17, 18, 230400, true},
        {"UART1 TX18 RX17 @230400 +start (swap)", UART_NUM_1, 18, 17, 230400, true},
        {"UART1 TX17 RX18 @115200 nocs",   UART_NUM_1, 17, 18, 115200, false},
        {"UART2 TX36 RX35 @230400 +start", UART_NUM_2, 36, 35, 230400, true},
        {"UART2 TX35 RX36 @230400 +start (swap)", UART_NUM_2, 35, 36, 230400, true},
    };
    uint8_t buf[512];
    static const uint8_t start_cmd[2] = {0xA5, 0x60};
    for (unsigned i = 0; i < sizeof(cfgs)/sizeof(cfgs[0]); i++) {
        uart_port_t port = cfgs[i].port;
        uart_config_t c = {
            .baud_rate = cfgs[i].baud, .data_bits = UART_DATA_8_BITS,
            .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
            .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
        };
        if (uart_driver_install(port, 4096, 0, 0, NULL, 0) != ESP_OK) {
            ESP_LOGW(TAG, "probe %s: install fail", cfgs[i].name);
            continue;
        }
        uart_param_config(port, &c);
        uart_set_pin(port, cfgs[i].tx, cfgs[i].rx, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
        if (cfgs[i].send_start) {
            for (int k = 0; k < 3; k++) {
                uart_write_bytes(port, (const char *)start_cmd, 2);
                uart_wait_tx_done(port, pdMS_TO_TICKS(50));
                vTaskDelay(pdMS_TO_TICKS(40));
            }
        }
        int total = 0, nf = 0;
        uint8_t first[8] = {0};
        TickType_t t0 = xTaskGetTickCount();
        while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(1800)) {
            int n = uart_read_bytes(port, buf, sizeof(buf), pdMS_TO_TICKS(50));
            for (int k = 0; k < n && nf < 8; k++) first[nf++] = buf[k];
            if (n > 0) total += n;
        }
        ESP_LOGW(TAG, "probe %s: bytes=%d first=%02X %02X %02X %02X %02X %02X %02X %02X",
                 cfgs[i].name, total, first[0], first[1], first[2], first[3],
                 first[4], first[5], first[6], first[7]);
        uart_driver_delete(port);
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

'''
marker = 'static void lidar_diag(void)\n'
assert marker in t
t = t.replace(marker, code + marker, 1)

old = '    lidar_diag();\n    lidar_uart_init();\n'
assert old in t
t = t.replace(old, '    lidar_diag();\n    lidar_probe_matrix();\n    lidar_uart_init();\n', 1)
open(p, 'w', encoding='utf-8').write(t)
print('matrix patched')
