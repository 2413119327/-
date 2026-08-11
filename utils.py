"""
小智助手 —— 后勤部
负责加载配置文件、设置日志记录，让核心逻辑保持清爽。
"""

import os
import yaml
import logging
from typing import Dict, Any


def load_config(path: str = "config.yaml") -> Dict[str, Any]:
    """
    读取 YAML 配置文件。
    如果没有找到文件，就用一套默认配置顶上，保证程序不会直接崩溃。
    """
    default = {
        "openai": {
            "api_key": "",
            "model": "gpt-3.5-turbo",
            "base_url": ""
        },
        "logging": {
            "level": "INFO",    # 可以改成 DEBUG 看更详细的日志
            "file": "agent.log"
        }
    }
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        user = yaml.safe_load(f) or {}
    # 用用户的配置覆盖默认值
    default.update(user)
    return default


def setup_logging(cfg: Dict[str, Any]):
    """
    根据配置初始化日志系统。
    日志会同时输出到文件和控制台，方便开发时查看和事后排查问题。
    """
    level = getattr(logging, cfg.get("level", "INFO").upper(), logging.INFO)
    log_file = cfg.get("file", "agent.log")
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
    # 减少第三方库的日志噪音
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)