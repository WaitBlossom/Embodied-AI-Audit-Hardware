#!/usr/bin/env python3
"""探测 6：持续交替发 STOP {A5 65} 8s / START {A5 60} 8s（UART1 TX17/RX18 @230400），
LED1(GPIO48) 在 STOP 阶段点亮、START 阶段熄灭，方便肉眼观察电机是否响应命令。
无限循环，直到重新烧录别的固件。
"""
import os, re

p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p, encoding='utf-8').read()
if 'PROBE6' in t:
    print('already probe6'); raise SystemExit(0)

newfn = r'''static void lidar_probe_matrix(void)
{
    /* PROBE6: 无限循环 STOP 8s / START 8s，LED1 亮=STOP 阶段 */
    uint8_t buf[512];
    static const uint8_t stop_cmd[2]  = {0xA5, 0x65};
    static const uint8_t start_cmd[2] = {0xA5, 0x60};
    gpio_config_t led = { .pin_bit_mask = 1ULL << 48, .mode = GPIO_MODE_OUTPUT };
    gpio_config(&led);
    gpio_set_level(GPIO_NUM_48, 0);

    uart_config_t c = {
        .baud_rate = 230400, .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
    };
    uart_driver_install(UART_NUM_1, 4096, 0, 0, NULL, 0);
    uart_param_config(UART_NUM_1, &c);
    uart_set_pin(UART_NUM_1, 17, 18, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
    ESP_LOGW(TAG, "PROBE6 start: alternating STOP(8s, LED on) / START(8s, LED off)");

    for (int cyc = 0; cyc < 1000; cyc++) {
        for (int phase = 0; phase < 2; phase++) {
            bool is_stop = (phase == 0);
            const uint8_t *cmd = is_stop ? stop_cmd : start_cmd;
            gpio_set_level(GPIO_NUM_48, is_stop ? 1 : 0);
            /* 进入 STOP 阶段前先发一次停止；进入 START 阶段前先发一次启动 */
            uart_write_bytes(UART_NUM_1, (const char *)cmd, 2);
            int total = 0, aa55 = 0, prev = 0;
            TickType_t t0 = xTaskGetTickCount();
            TickType_t last_send = 0;
            while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(8000)) {
                if ((xTaskGetTickCount() - last_send) > pdMS_TO_TICKS(500)) {
                    last_send = xTaskGetTickCount();
                    uart_write_bytes(UART_NUM_1, (const char *)cmd, 2);
                }
                int n = uart_read_bytes(UART_NUM_1, buf, sizeof(buf), pdMS_TO_TICKS(20));
                for (int k = 0; k < n; k++) {
                    if (prev == 0xAA && buf[k] == 0x55) aa55++;
                    prev = buf[k];
                }
                if (n > 0) total += n;
            }
            ESP_LOGW(TAG, "PROBE6 cyc=%d %s: bytes=%d aa55=%d", cyc, is_stop ? "STOP " : "START", total, aa55);
        }
    }
    /* 不会走到这里 */
}

'''
pat = re.compile(r'static void lidar_uart_cfg\(uart_port_t port, int tx, int rx, int baud\)\n\{.*?\n\}\n\nstatic void lidar_probe_matrix\(void\)\n\{.*?\n\}\n\n(?=static void lidar_diag)', re.S)
assert pat.search(t), 'probe5 block not found'
t = pat.sub(lambda m: newfn, t, count=1)
open(p, 'w', encoding='utf-8').write(t)
print('probe6 patched')
