import os
p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p).read()
if 'lidar_pin_scan' in t:
    print('already scanned')
    raise SystemExit(0)

code = r'''
/* 临时诊断：用 UART2 RX 扫描各候选 GPIO 是否有 115200 字节流 */
static void lidar_pin_scan(void)
{
    const int pins[] = {18,17,35,36,9,10,15,21,38,46,1,2,3,39,40,41,42,4,5,6,7,8,11,12,13,14,16,45,47};
    uint8_t buf[256];
    for (unsigned i = 0; i < sizeof(pins)/sizeof(pins[0]); i++) {
        int pin = pins[i];
        uart_config_t cfg = {
            .baud_rate = 115200, .data_bits = UART_DATA_8_BITS,
            .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
            .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
        };
        if (uart_driver_install(UART_NUM_2, 2048, 0, 0, NULL, 0) != ESP_OK) {
            ESP_LOGE(TAG, "SCAN install fail");
            return;
        }
        uart_param_config(UART_NUM_2, &cfg);
        uart_set_pin(UART_NUM_2, 48, pin, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
        gpio_set_pull_mode((gpio_num_t)pin, GPIO_PULLUP_ONLY);
        vTaskDelay(pdMS_TO_TICKS(30));
        uart_flush_input(UART_NUM_2);
        int total = 0;
        uint8_t first[8] = {0};
        int nf = 0;
        TickType_t t0 = xTaskGetTickCount();
        while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(260)) {
            int n = uart_read_bytes(UART_NUM_2, buf, sizeof(buf), pdMS_TO_TICKS(30));
            if (n > 0) {
                for (int k = 0; k < n && nf < 8; k++) first[nf++] = buf[k];
                total += n;
            }
        }
        if (total > 0) {
            ESP_LOGW(TAG, "SCAN gpio=%d bytes=%d first=%02X %02X %02X %02X %02X %02X %02X %02X",
                     pin, total, first[0], first[1], first[2], first[3],
                     first[4], first[5], first[6], first[7]);
        }
        uart_driver_delete(UART_NUM_2);
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    ESP_LOGW(TAG, "SCAN done");
}

'''
marker = 'void app_main(void)'
t = t.replace(marker, code + marker, 1)
old = '    ESP_LOGI(TAG, "s3_esp32_wifi V2 (WiFi UDP + X3 Pro lidar) 启动");\n'
assert old in t
t = t.replace(old, old + '\n    lidar_pin_scan();\n', 1)
open(p, 'w').write(t)
print('scan inserted')
