#!/usr/bin/env python3
"""探测 4：判断雷达是否收到命令、UART1 硬件是否正常。
替换 lidar_probe_matrix 为：
  0) UART1 内部回环自检（确认 UART 驱动/收发正常）
  1) 正常接线 TX17/RX18 @230400，循环 [只发 STOP {A5,65} 10s -> 只发 START {A5,60} 10s] x2
  2) 反接 TX18/RX17 @230400，[STOP 8s -> START 8s] x1
每阶段打印 收到的字节数/AA55 包头数/前若干字节。观察点：STOP 阶段雷达电机应停转，START 应转。
"""
import os, re

p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p, encoding='utf-8').read()
if 'PROBE4' in t:
    print('already probe4'); raise SystemExit(0)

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
    ESP_LOGW(TAG, "PROBE4 cfg port=%d tx=%d rx=%d baud=%d set_pin=%d", (int)port, tx, rx, baud, (int)e);
}

static void lidar_probe_matrix(void)
{
    /* PROBE4 */
    uint8_t buf[1024];
    static const uint8_t stop_cmd[2]  = {0xA5, 0x65};
    static const uint8_t start_cmd[2] = {0xA5, 0x60};

    /* 0) 内部回环 */
    {
        lidar_uart_cfg(UART_NUM_1, 17, 18, 230400);
        uart_set_loop_back(UART_NUM_1, true);
        uint8_t tx[4] = {0x55, 0xAA, 0x12, 0x34};
        uart_write_bytes(UART_NUM_1, (const char *)tx, 4);
        vTaskDelay(pdMS_TO_TICKS(50));
        int n = uart_read_bytes(UART_NUM_1, buf, sizeof(buf), pdMS_TO_TICKS(100));
        ESP_LOGW(TAG, "PROBE4 loopback got=%d: %02X %02X %02X %02X", n,
                 n>0?buf[0]:0, n>1?buf[1]:0, n>2?buf[2]:0, n>3?buf[3]:0);
        uart_set_loop_back(UART_NUM_1, false);
        uart_driver_delete(UART_NUM_1);
        vTaskDelay(pdMS_TO_TICKS(50));
    }

    struct { const char *tag; int tx; int rx; bool stop; int dur_ms; } steps[] = {
        {"nl-stop-1",  17, 18, true,  10000},
        {"nl-start-1", 17, 18, false, 10000},
        {"nl-stop-2",  17, 18, true,  10000},
        {"nl-start-2", 17, 18, false, 10000},
        {"sw-stop",    18, 17, true,   8000},
        {"sw-start",   18, 17, false,  8000},
    };
    /* 正常方向 UART1 一次配置，跑前 4 步；换方向时重配 */
    lidar_uart_cfg(UART_NUM_1, 17, 18, 230400);
    int cur_tx = 17, cur_rx = 18;
    for (unsigned i = 0; i < sizeof(steps)/sizeof(steps[0]); i++) {
        if (steps[i].tx != cur_tx || steps[i].rx != cur_rx) {
            uart_driver_delete(UART_NUM_1);
            vTaskDelay(pdMS_TO_TICKS(100));
            lidar_uart_cfg(UART_NUM_1, steps[i].tx, steps[i].rx, 230400);
            cur_tx = steps[i].tx; cur_rx = steps[i].rx;
        }
        const uint8_t *cmd = steps[i].stop ? stop_cmd : start_cmd;
        int total = 0, aa55 = 0, prev = 0;
        uint8_t first[16] = {0}; int nf = 0;
        TickType_t t0 = xTaskGetTickCount();
        TickType_t last_send = 0;
        while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(steps[i].dur_ms)) {
            if ((xTaskGetTickCount() - last_send) > pdMS_TO_TICKS(100)) {
                last_send = xTaskGetTickCount();
                uart_write_bytes(UART_NUM_1, (const char *)cmd, 2);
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
        ESP_LOGW(TAG, "PROBE4 %s: bytes=%d aa55=%d first16=%02X %02X %02X %02X %02X %02X %02X %02X",
                 steps[i].tag, total, aa55, first[0], first[1], first[2], first[3],
                 first[4], first[5], first[6], first[7]);
        /* 每个阶段都再打印一次（不依赖是否收到数据） */
    }
    uart_driver_delete(UART_NUM_1);
    vTaskDelay(pdMS_TO_TICKS(100));
}

'''
pat = re.compile(r'static void lidar_probe_matrix\(void\)\n\{.*?\n\}\n\n(?=static void lidar_diag)', re.S)
assert pat.search(t), 'matrix not found'
t = pat.sub(lambda m: newfn, t, count=1)
open(p, 'w', encoding='utf-8').write(t)
print('probe4 patched')
