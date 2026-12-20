#!/usr/bin/env python3
"""给 T-mini Plus 固件加一次性上电诊断：
  - GPIO18 (UART1 RX) 下拉/上拉读数：判断雷达 TX 是否在驱动该线（驱动高=雷达已上电，悬空=没供电/没接）
  - GPIO3 (电池检测 ADC1_CH2) 原始值：判断 12V 电池是否接入
运行（WSL）： python3 /mnt/d/ClaudeCode/projects/ProLab/scripts/patch_tmini_diag.py
"""
import os

base = os.path.expanduser('~/ProjectLab/s3_esp32_wifi/main')
p = os.path.join(base, 'main.c')
t = open(p, encoding='utf-8').read()
if 'lidar_diag' in t:
    print('already has diag'); raise SystemExit(0)

t = t.replace('#include "driver/gpio.h"\n', '#include "driver/gpio.h"\n#include "esp_adc/adc_oneshot.h"\n', 1)

diag = '''static void lidar_diag(void)
{
    /* 1) UART1 RX(GPIO18) 线电平：雷达上电且 TX 空闲时应被驱动为高 */
    gpio_config_t io = {
        .pin_bit_mask = 1ULL << LIDAR_RX_GPIO,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_ENABLE,
    };
    gpio_config(&io);
    vTaskDelay(pdMS_TO_TICKS(10));
    int pd = gpio_get_level(LIDAR_RX_GPIO);
    io.pull_down_en = GPIO_PULLDOWN_DISABLE;
    io.pull_up_en = GPIO_PULLUP_ENABLE;
    gpio_config(&io);
    vTaskDelay(pdMS_TO_TICKS(10));
    int pu = gpio_get_level(LIDAR_RX_GPIO);

    /* 2) 电池检测 GPIO3 = ADC1_CH2 */
    int adc_raw = -1;
    adc_oneshot_unit_handle_t h = NULL;
    adc_oneshot_unit_init_cfg_t ic = { .unit_id = ADC_UNIT_1 };
    if (adc_oneshot_new_unit(&ic, &h) == ESP_OK) {
        adc_oneshot_chan_cfg_t cc = { .atten = ADC_ATTEN_DB_12, .bitwidth = ADC_BITWIDTH_DEFAULT };
        adc_oneshot_config_channel(h, ADC_CHANNEL_2, &cc);
        adc_oneshot_read(h, ADC_CHANNEL_2, &adc_raw);
        adc_oneshot_del_unit(h);
    }
    ESP_LOGW(TAG, "diag: GPIO18 pulldown=%d pullup=%d (1/1=雷达在驱动高电平; 0/1=悬空未供电) | batt GPIO3 adc_raw=%d (~%d mV)",
             pd, pu, adc_raw, adc_raw < 0 ? -1 : adc_raw * 3100 / 4095);
}

'''
marker = 'static const uint8_t s_lidar_start_cmd[2] = {0xA5, 0x60};\n'
assert marker in t
t = t.replace(marker, diag + marker, 1)

old = '    lidar_uart_init();\n    /* T-mini Plus 必须收到启动命令'
assert old in t
t = t.replace(old, '    lidar_diag();\n    lidar_uart_init();\n    /* T-mini Plus 必须收到启动命令', 1)
open(p, 'w', encoding='utf-8').write(t)

cm = os.path.join(base, 'CMakeLists.txt')
c = open(cm, encoding='utf-8').read()
if 'esp_adc' not in c:
    c = c.replace('REQUIRES esp_wifi', 'REQUIRES esp_adc esp_wifi', 1)
    open(cm, 'w', encoding='utf-8').write(c)
print('diag patched')
