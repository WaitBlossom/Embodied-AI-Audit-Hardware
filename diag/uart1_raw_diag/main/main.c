/*
 * uart1_raw_diag — UART1 原始接收诊断固件（独立应用，不含 WiFi/micro-ROS）
 *
 * 依据《YDLIDAR X3 Pro 接入 ... UART 无数据故障排查任务书》阶段 B/C，以及 X3 接口定义：
 *   - 雷达端 4 针：VCC(5V) / Tx(数据输出) / GND / M_CTR(电机控制输入)
 *   - 主控 UART1 只用 RX = GPIO18 接收雷达 Tx；TX 不再占用 GPIO17
 *   - 原 TX 引脚 GPIO17 改作独立 GPIO 输出，用 LEDC PWM 驱动雷达 M_CTR：
 *       10 kHz、3.3Vpp、占空比 ≈ 37% -> 约 6Hz 扫描（X3 手册图 3）
 *       占空比 100% 等效恒高 -> 默认 6Hz；0% 等效恒低 -> 停转
 *   - 单一任务读取 UART1；日志：初始化返回码、参数、每秒 rx_bytes、超时次数、收到数据时 hexdump
 *   - 不向雷达发送任何 UART 命令（X3 Pro 上电/转动即自动按 115200 连续输出）
 */
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_err.h"
#include "driver/uart.h"
#include "driver/gpio.h"
#include "driver/ledc.h"

#define TAG "UART1_DIAG"

#define DIAG_UART       UART_NUM_1
#define DIAG_RX_GPIO    18
#define DIAG_BAUD       115200
#define DIAG_RX_BUF     2048
#define DIAG_TX_BUF     0          /* 只用 RX，不需要 TX buffer */

#define MCTR_GPIO       17         /* 原 UART1 TX 引脚，现作 M_CTR 控制输出 */
#define MCTR_PWM_HZ     10000      /* X3 M_CTR PWM 频率规格 10 kHz */
#define MCTR_DUTY_PCT   37         /* 37% -> 约 6 Hz（100%=恒高=默认 6Hz；0%=停转） */
#define MCTR_RES        LEDC_TIMER_10_BIT
#define MCTR_TIMER      LEDC_TIMER_0
#define MCTR_CHANNEL    LEDC_CHANNEL_0
#define MCTR_MODE       LEDC_LOW_SPEED_MODE

static esp_err_t mctr_pwm_init(void)
{
    esp_err_t e;
    ledc_timer_config_t t = {
        .speed_mode      = MCTR_MODE,
        .duty_resolution = MCTR_RES,
        .timer_num       = MCTR_TIMER,
        .freq_hz         = MCTR_PWM_HZ,
        .clk_cfg         = LEDC_AUTO_CLK,
    };
    e = ledc_timer_config(&t);
    if (e != ESP_OK) return e;

    uint32_t full = (1U << 10) - 1;               /* 10-bit: 0..1023 */
    uint32_t duty = (full * MCTR_DUTY_PCT) / 100U;
    ledc_channel_config_t ch = {
        .gpio_num   = MCTR_GPIO,
        .speed_mode = MCTR_MODE,
        .channel    = MCTR_CHANNEL,
        .intr_type  = LEDC_INTR_DISABLE,
        .timer_sel  = MCTR_TIMER,
        .duty       = (int)duty,
        .hpoint     = 0,
    };
    e = ledc_channel_config(&ch);
    if (e != ESP_OK) return e;
    ledc_update_duty(MCTR_MODE, MCTR_CHANNEL);
    return ESP_OK;
}

void app_main(void)
{
    /* ---- 1) M_CTR：GPIO17 作为独立 PWM 输出 ---- */
    esp_err_t em = mctr_pwm_init();
    ESP_LOGW(TAG, "M_CTR PWM GPIO%d: %d Hz, duty=%d%% (10-bit=%d/1023) -> %d (%s)",
             MCTR_GPIO, MCTR_PWM_HZ, MCTR_DUTY_PCT,
             (((1U << 10) - 1) * MCTR_DUTY_PCT) / 100U,
             (int)em, esp_err_to_name(em));

    /* ---- 2) UART1：只开 RX = GPIO18，TX 不分配引脚（UART_PIN_NO_CHANGE） ---- */
    uart_config_t cfg = {
        .baud_rate = DIAG_BAUD,
        .data_bits = UART_DATA_8_BITS,
        .parity    = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };

    esp_err_t e;
    e = uart_param_config(DIAG_UART, &cfg);
    ESP_LOGW(TAG, "uart_param_config(UART%d, %d 8N1) -> %d (%s)",
             (int)DIAG_UART, DIAG_BAUD, (int)e, esp_err_to_name(e));
    if (e != ESP_OK) { return; }

    e = uart_set_pin(DIAG_UART, UART_PIN_NO_CHANGE, DIAG_RX_GPIO, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
    ESP_LOGW(TAG, "uart_set_pin(UART%d, TX=NONE, RX=GPIO%d) -> %d (%s)",
             (int)DIAG_UART, DIAG_RX_GPIO, (int)e, esp_err_to_name(e));
    if (e != ESP_OK) { return; }

    e = uart_driver_install(DIAG_UART, DIAG_RX_BUF, DIAG_TX_BUF, 0, NULL, 0);
    ESP_LOGW(TAG, "uart_driver_install(UART%d, rx_buf=%d, tx_buf=%d) -> %d (%s)",
             (int)DIAG_UART, DIAG_RX_BUF, DIAG_TX_BUF, (int)e, esp_err_to_name(e));
    if (e != ESP_OK) { return; }

    ESP_LOGW(TAG, "READY: UART%d RX only = GPIO%d %d 8N1; M_CTR = GPIO%d PWM %dHz %d%%; no TX, single reader task",
             (int)DIAG_UART, DIAG_RX_GPIO, DIAG_BAUD, MCTR_GPIO, MCTR_PWM_HZ, MCTR_DUTY_PCT);

    uint8_t buf[256];
    uint64_t total_rx = 0;
    uint32_t chunks = 0, timeouts = 0, dumps = 0;
    uint32_t t0 = xTaskGetTickCount();
    uint32_t last_report = t0;

    while (1) {
        int len = uart_read_bytes(DIAG_UART, buf, sizeof(buf), pdMS_TO_TICKS(100));
        if (len > 0) {
            chunks++;
            total_rx += (uint64_t)len;
            if (dumps < 8) {
                dumps++;
                printf("UART1 RX len=%d total=%llu: ", len, (unsigned long long)total_rx);
                for (int i = 0; i < len; ++i) printf("%02X ", buf[i]);
                printf("\n");
            }
        } else {
            timeouts++;
        }
        uint32_t now = xTaskGetTickCount();
        if ((now - last_report) >= pdMS_TO_TICKS(1000)) {
            last_report = now;
            ESP_LOGI(TAG, "t=%lus rx_bytes=%llu chunks=%u timeouts=%u",
                     (unsigned long)((now - t0) * portTICK_PERIOD_MS / 1000),
                     (unsigned long long)total_rx, (unsigned)chunks, (unsigned)timeouts);
        }
    }
}
