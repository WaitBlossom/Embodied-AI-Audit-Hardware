#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 review 意见生成修改版简历 docx（保留原模板样式，不覆盖原文件）。
输出：D:\\ClaudeCode\\projects\\ProLab\\resume_review_20261222\\李睿-简历-芯原微电子-平台软件开发工程师-修改版.docx
"""
import copy
from pathlib import Path

from docx import Document
from docx.shared import Pt

SRC = Path(r"E:\桌面\电子科大相关通知\实习\李睿-简历-芯原微电子-平台软件开发工程师.docx")
OUT_DIR = Path(r"D:\ClaudeCode\projects\ProLab\resume_review_20261222")
OUT = OUT_DIR / "李睿-简历-芯原微电子-平台软件开发工程师-修改版.docx"


def delete_para(p):
    el = p._p
    el.getparent().remove(el)


def set_bullet(p, label, text):
    """p 的 runs: [▪ , bold_label, body]。label 为空则该 run 清空（纯句子 bullet）。"""
    rs = p.runs
    assert len(rs) == 3, (len(rs), p.text[:30])
    rs[1].text = label
    rs[2].text = text


def bump_body_size(doc, old_pt=8.5, new_pt=9.0):
    """把正文 8.5pt 提到 9.0pt（sz 17 -> 18），标题保持不动。"""
    for p in doc.paragraphs:
        for r in p.runs:
            if r.font.size is not None and abs(r.font.size.pt - old_pt) < 0.01:
                r.font.size = Pt(new_pt)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document(str(SRC))
    ps = list(doc.paragraphs)

    # 主修课程精简一点（保留嵌入式相关）
    ps[5].runs[1].text = "C 语言、数据结构与算法、计算机组成原理、操作系统、计算机网络、嵌入式 OS、Linux 系统编程。"

    # 岗位匹配 -> 个人简介（删掉 3 条 JD 镜像 bullet，换成 1 段自然叙述）
    ps[6].runs[0].text = "个人简介"
    summary = ("软件工程（嵌入式系统）在读，做过传感器算法的离线评测和 C/Python 对照验证、"
               "Linux 下的 HTTP 服务与并发压测，也接入过云端 LLM/VLM 接口做批量评测。"
               "习惯先用 AI 辅助写初版，再用测试、日志和对照数据复核。")
    s = ps[7]
    s.runs[0].text = ""
    s.runs[1].text = ""
    s.runs[2].text = summary
    # 去掉悬挂缩进，变成普通段落
    pPr = s._p.pPr
    for ind in pPr.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}ind'):
        pPr.remove(ind)
    delete_para(ps[8])
    delete_para(ps[9])

    # 专业技能：4 条 -> 3 条（删去第 4 条，合并评测/调试内容）
    set_bullet(ps[11], "语言与工具：",
               "Python、C（主力）/ C++、Shell、HTML/CSS/JS、Verilog；"
               "GCC / MinGW、GDB、Makefile / CMake、Git、Linux（Ubuntu/WSL2）、Windows。")
    set_bullet(ps[12], "嵌入式与平台：",
               "FreeRTOS / ESP-IDF、ROS2、micro-ROS、VeriHealthi QEMU / MCU SDK、adb、NDK/JNI；"
               "串口 / UDP 调试、日志定位。")
    set_bullet(ps[13], "接口与评测：",
               "HTTP/1.1（Keep-Alive）、REST / JSON API、JSON Schema、OpenAI 兼容 API（LLM / VLM）、"
               "Basic / JWT、BLE GATT；Shell + Python socket 自动化测试/压测、指标绘图。")
    delete_para(ps[14])

    # 项目 1 腕式 IMU
    set_bullet(ps[17], "",
               "在 VeriHealthi QEMU / MCU SDK 上跑通 6 轴 IMU（50 Hz）采集 → 5 类手势在线识别 → "
               "BLE 自定义 GATT Notify（6 字节打包）上报的完整链路，涉及 VPI 事件任务通信、"
               "ISR 极简处理和 CRC32 校验。")
    set_bullet(ps[18], "",
               "发现数据集中 up/down 数据镜像（MD5 一致、标注互补）；从 FFT/STFT + 随机森林基准改为"
               "因果 IIR + 能量包络 + 5 维特征 + 对角马氏拒识的轻量时域算法，留一被试交叉验证准确率 94.4%，"
               "macro-F1 0.939，AUC 0.981。")
    set_bullet(ps[19], "",
               "将 Python 算法逐函数改写成纯单精度、零动态分配的 C 代码，状态缓冲由 12.4 KB 降到 3.1 KB；"
               "在 Windows（MinGW）用 manifest 驱动的对照程序对 361 个数据文件、14,519 个事件逐事件比对，"
               "标签全部一致、时间戳偏差 0 ms；另实现多条件融合计步（97.5%，步数差 0）。")

    # 项目 2 MiniWeb
    set_bullet(ps[21], "",
               "Linux 下用 C 实现 HTTP/1.1 服务器：cJSON 解析 server.json 驱动 17 条路由与校验，"
               "支持 Keep-Alive、Basic 与纯 C 实现的 SHA-256/HMAC JWT 认证；提供 /status JSON、"
               "/search GET/POST（20 万条中英文数据 BST 索引）及静态博客/搜索页。")
    set_bullet(ps[22], "",
               "实现 fork、线程池、select、epoll、Master-Worker（EPOLLEXCLUSIVE + COW）五种并发模型，"
               "写了 14 个 Shell 回归脚本和 Python socket 压测绘图工具；8 轮 × 10,000 请求压测下 "
               "epoll 与 Master-Worker 约 3,576 / 3,600 QPS。")
    set_bullet(ps[23], "",
               "框架初版由 AI 辅助生成，我负责接口拆分与关键改造（搜索改 AND 过滤、HTML/JSON 双模式），"
               "并用 gdb + debug-log 定位修复 SO_RCVTIMEO 阻塞、CSP 拦截、Base64URL padding 和查询参数路由匹配问题。")

    # 项目 3 具身智能（标题加 VLM；2 条 -> 3 条，补多模态评测）
    ps[24].runs[1].text = " ｜ 综合设计项目（III） · Python · 云端 API · VLM · Web 看板"
    set_bullet(ps[25], "",
               "用 Python 接入 OpenAI 兼容的 LLM 接口（环境变量管理密钥，处理了代理和 httpx/brotli 版本兼容），"
               "用 JSON Schema 两道校验拦截非法工具调用；写了单页审计看板原型，含守门校验和证据链时间线。")
    set_bullet(ps[26], "",
               "编写批量审计脚本（2 条指令 × 2 个温度 × 10 次），统计一致率、变体数和离群样本并输出 CSV 与原始日志；"
               "排查 navigate_to 服务并修复 3 个 AI 生成代码缺陷——回调名 handle 与 rclpy.Node.handle 冲突、"
               "Ctrl+C 二次 shutdown、yaw_to_quat 四元数错解包，同时处理 DDS 端点发现延迟（约 1.2 s）导致的 /initialpose 丢失。")
    # 新增第 3 条 bullet（复制 ps[26] 的 XML，插到其后）
    new_p = copy.deepcopy(ps[26]._p)
    ps[26]._p.addnext(new_p)
    from docx.text.paragraph import Paragraph
    p_new = Paragraph(new_p, ps[26]._parent)
    set_bullet(p_new, "",
               "接入 DeepSeek VLM（OpenAI 兼容）做图片问答，在问题后逐字追加三句约束"
               "（只描述确定看到的 / 看不清必须说看不清 / 标注画面依据），并与同帧 YOLO 检测标签做"
               "三态一致性核对（consistent / conflict / uncertain）及仲裁规则整理。")

    # 项目 4 ARM-Linux / 机器人
    set_bullet(ps[28], "",
               "基于 Exynos 4412 交叉编译静态 gdbserver，用 adb + GDB 7.12 远程调试，并用 NDK/JNI 打包 APK；"
               "Verilog 实现时钟、密码锁和状态机。")
    set_bullet(ps[29], "",
               "综合项目 I：ESP32-S3 + micro-ROS 麦轮竞速小车，10 ms 控制周期读 ICM42670P 六轴，"
               "互补滤波估计翻滚角，超过 30° 立即切断四路 PWM 并点亮 LED 报警；霍尔测速 + 增量式 PID 调速，"
               "打通 ROS2 话题。")

    # 自我评价
    ps[31].runs[0].text = ""
    ps[31].runs[1].text = ("三个项目分别覆盖算法评测与跨平台回归、Linux/Windows 下的工具与服务、云 API 接入和自动化审计。"
                           "遇到问题通常先复现、看日志再动手改；AI 生成的代码会补测试或对照数据验证后再算完成。")

    # 正文字号 8.5 -> 9.0
    bump_body_size(doc, 8.5, 9.0)

    doc.save(str(OUT))
    print("saved:", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
