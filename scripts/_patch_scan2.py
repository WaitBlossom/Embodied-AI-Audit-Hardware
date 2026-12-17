import os
p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p).read()
if 'lidar_pin_scan' in t:
    print('has scan already')
    raise SystemExit(0)
code = r'''
static void lidar_pin_scan(void)
{
    /* 仅扫描剩余候选脚，绝不碰 GPIO47(蜂鸣器) */
    const int pins[] = {17,18,25,33,34,37,35,36};
    uint8_t buf[256];
    for (unsigned i = 0; i < sizeof(pins)/sizeof(pins[0]); i++) {
        int pin = pins[i];
        uart_config_t cfg = {
            .baud_rate = 115200, .data_bits = UART_DATA_8_BITS,
            .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
            .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
        };
        if (uart_driver_install(UART_NUM_2, 2048, 0, 0, NULL, 0) != ESP_OK) {
            ESP_LOGE(TAG, "SCAN install fail"); return;
        }
        uart_param_config(UART_NUM_2, &cfg);
        esp_err_t ep = uart_set_pin(UART_NUM_2, 45, pin, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
        vTaskDelay(pdMS_TO_TICKS(30));
        uart_flush_input(UART_NUM_2);
        int total = 0; uint8_t first[8] = {0}; int nf = 0;
        TickType_t t0 = xTaskGetTickCount();
        while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(300)) {
            int n = uart_read_bytes(UART_NUM_2, buf, sizeof(buf), pdMS_TO_TICKS(30));
            if (n > 0) { for (int k = 0; k < n && nf < 8; k++) first[nf++] = buf[k]; total += n; }
        }
        ESP_LOGW(TAG, "SCAN gpio=%d setpin_err=%d bytes=%d first=%02X %02X %02X %02X",
                 pin, (int)ep, total, first[0], first[1], first[2], first[3]);
        uart_driver_delete(UART_NUM_2);
        vTaskDelay(pdMS_TO_TICKS(20));
    }
    ESP_LOGW(TAG, "SCAN done");
}

'''
t = t.replace('void app_main(void)', code + 'void app_main(void)', 1)
old = '    ESP_LOGI(TAG, "s3_esp32_wifi V2 (WiFi UDP + X3 Pro lidar) 启动");\n'
assert old in t
t = t.replace(old, old + '\n    lidar_pin_scan();\n', 1)
open(p, 'w').write(t)
print('safe scan inserted')
