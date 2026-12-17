import os
p = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main/main.c')
t = open(p).read()
if 'lidar_pin_scan' in t:
    print('already')
    raise SystemExit(0)

code = r'''
/* 临时诊断：先验证 UART 驱动回读，再按正确顺序扫描候选 RX 脚（绝不碰 GPIO47/48） */
static void lidar_pin_scan(void)
{
    uint8_t buf[256];
    /* 1) 内部 loopback：确认 UART 驱动/读取逻辑正常 */
    {
        uart_config_t cfg = {
            .baud_rate = 115200, .data_bits = UART_DATA_8_BITS,
            .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
            .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
        };
        uart_param_config(UART_NUM_1, &cfg);
        uart_set_pin(UART_NUM_1, 17, 18, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
        uart_driver_install(UART_NUM_1, 2048, 0, 0, NULL, 0);
        uart_set_loop_back(UART_NUM_1, true);
        uint8_t tx[4] = {0x55, 0xAA, 0x12, 0x34};
        uart_write_bytes(UART_NUM_1, (const char*)tx, 4);
        vTaskDelay(pdMS_TO_TICKS(50));
        int n = uart_read_bytes(UART_NUM_1, buf, sizeof(buf), pdMS_TO_TICKS(100));
        ESP_LOGW(TAG, "LOOPBACK uart1 got=%d bytes=%02X %02X %02X %02X", n,
                 n>0?buf[0]:0, n>1?buf[1]:0, n>2?buf[2]:0, n>3?buf[3]:0);
        uart_set_loop_back(UART_NUM_1, false);
        uart_driver_delete(UART_NUM_1);
        vTaskDelay(pdMS_TO_TICKS(50));
    }
    /* 2) 扫描候选脚（TX 用 GPIO45 仅空闲高，不驱动蜂鸣器 GPIO47） */
    const int pins[] = {17,18,35,36,25,33,34,37,9,10,15,21,38,46,1,2,3,39,40,41,42,4,5,6,7,8,11,12,13,14,16,45};
    for (unsigned i = 0; i < sizeof(pins)/sizeof(pins[0]); i++) {
        int pin = pins[i];
        if (pin == 45) { /* 作为 TX 用，不作为 RX */ }
        uart_config_t cfg = {
            .baud_rate = 115200, .data_bits = UART_DATA_8_BITS,
            .parity = UART_PARITY_DISABLE, .stop_bits = UART_STOP_BITS_1,
            .flow_ctrl = UART_HW_FLOWCTRL_DISABLE, .source_clk = UART_SCLK_DEFAULT,
        };
        uart_param_config(UART_NUM_2, &cfg);
        esp_err_t ep = uart_set_pin(UART_NUM_2, 48, pin, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
        esp_err_t ei = uart_driver_install(UART_NUM_2, 2048, 0, 0, NULL, 0);
        vTaskDelay(pdMS_TO_TICKS(30));
        uart_flush_input(UART_NUM_2);
        int total = 0; uint8_t first[8] = {0}; int nf = 0;
        TickType_t t0 = xTaskGetTickCount();
        while ((xTaskGetTickCount() - t0) < pdMS_TO_TICKS(300)) {
            int n = uart_read_bytes(UART_NUM_2, buf, sizeof(buf), pdMS_TO_TICKS(30));
            if (n > 0) { for (int k = 0; k < n && nf < 8; k++) first[nf++] = buf[k]; total += n; }
        }
        if (total > 0)
            ESP_LOGW(TAG, "SCAN gpio=%d ep=%d ei=%d bytes=%d first=%02X %02X %02X %02X",
                     pin, (int)ep, (int)ei, total, first[0], first[1], first[2], first[3]);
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
print('scan3 inserted')
