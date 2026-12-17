# Zhixing Dashboard 引导与使用手册

> 织星·体系全景：loopback-only 的只读本地驾驶舱。

## 这是什么

一个**只读、仅本机回环**的驾驶舱：用 Python `http.server` 提供页面，
采集本地信号渲染「体系全景」，并配一组 Playwright 端到端用例。

## 安装

```bash
python3 -m pip install -r requirements.txt   # 或按需安装 pyyaml
bun install                                  # 端到端用例
```

## 快速开始

```bash
# 启动驾驶舱（仅 127.0.0.1）
python3 live_server.py

# 端到端
bun test tests/e2e/
```

## 命令参考

| 命令 | 用途 |
|---|---|
| `python3 live_server.py` | 启动只读驾驶舱 |
| `bun test tests/e2e/` | 页面端到端冒烟 |
| `uv run pytest tests/ -q` | 单元 / 集成测试（宿主态用例会按约定跳过） |

## 示例

- [`../examples/zhixing_demo.sh`](../examples/zhixing_demo.sh)

## 延伸阅读

- [README.md](../README.md) · [docs/GUIDE.md](GUIDE.md) · [../API.md](../API.md)
