"""
小智助手 —— 智能 Agent 核心 (小智大脑)
这个文件是小智的“大脑”，负责理解你说的话、决定用什么工具、把最终答案告诉你。
它使用 OpenAI 的 Function Calling 功能，像人类一样“思考-行动-观察”循环工作。
"""

import json
import logging
import os
from typing import List, Dict, Any, Generator
from openai import OpenAI
from tools import get_tools_schemas, execute_tool
from utils import load_config, setup_logging

# 设置一个日志记录器，方便我们跟踪小智的一举一动
logger = logging.getLogger(__name__)


class Agent:
    """小智的大脑，管理对话和工具调用"""

    def __init__(self):
        # 加载配置文件，比如 API Key 和模型名称
        self.config = load_config()
        # 按配置设置日志（等级、是否输出到文件等）
        setup_logging(self.config.get("logging", {}))
        # 创建 OpenAI 客户端（支持自定义接口地址，比如第三方代理）
        self.client = self._init_openai_client()
        # 默认使用的模型，可以在 config.yaml 里改
        self.model = self.config["openai"]["model"]
        # 对话历史：第一条是“系统提示”，告诉小智它的角色
        self.messages: List[Dict[str, Any]] = [
            {
                "role": "system",
                "content": "你是小智，一个贴心的智能管家，可以使用各种工具帮用户解决问题。请用中文回复，保持友好。"
            }
        ]
        # 最多连续调用工具的次数，防止无限循环
        self.max_iterations = 5

    def _init_openai_client(self) -> OpenAI:
        """初始化 OpenAI 客户端，优先用环境变量，其次用配置文件"""
        api_key = self.config["openai"].get("api_key") or os.getenv("OPENAI_API_KEY")
        base_url = self.config["openai"].get("base_url") or os.getenv("OPENAI_BASE_URL")
        if not api_key:
            raise ValueError("❌ 请设置 OpenAI API Key（在 config.yaml 里填，或设环境变量 OPENAI_API_KEY）")
        kwargs = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        return OpenAI(**kwargs)

    def _call_llm(self, tools: list = None):
        """
        把当前的对话历史发给大模型，问它下一步该做什么。
        如果传入了 tools，就是告诉模型“你可以使用这些工具”。
        """
        kwargs = {
            "model": self.model,
            "messages": self.messages,
            "temperature": 0.2,  # 让回答更稳定，减少随机性
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"  # 让模型自己决定要不要用工具
        response = self.client.chat.completions.create(**kwargs)
        return response.choices[0].message

    def chat(self, user_input: str) -> Generator[str, None, None]:
        """
        处理用户的一句话，返回小智的最终回复。
        这里用生成器返回，方便以后扩展流式输出（当前是一次性返回全部文本）。
        """
        # 把用户说的话记下来
        self.messages.append({"role": "user", "content": user_input})
        logger.info(f"👤 用户：{user_input}")

        iteration = 0
        # 获取当前所有可用的工具描述（告诉大模型有哪些武器）
        tools_schemas = get_tools_schemas()

        # 开始“思考-行动”循环
        while iteration < self.max_iterations:
            iteration += 1
            message = self._call_llm(tools=tools_schemas)

            # 如果模型没有请求工具，说明它已经有答案了，直接返回
            if not message.tool_calls:
                final_text = message.content or ""
                self.messages.append({"role": "assistant", "content": final_text})
                logger.info(f"🤖 小智：{final_text}")
                yield final_text
                return

            # 如果有工具调用，就逐个执行
            self.messages.append(message)  # 先把模型的“工具请求”记下来
            for tool_call in message.tool_calls:
                name = tool_call.function.name
                args = json.loads(tool_call.function.arguments)
                logger.info(f"🔧 调用工具：{name}，参数：{args}")
                # 真正执行工具
                result = execute_tool(name, args)
                logger.info(f"📋 工具结果：{result}")
                # 把工具执行结果也记录到对话历史里，这样模型就能看到
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })

        # 如果循环太多次还没结果，就强制让模型根据已有信息总结一下
        logger.warning("循环次数达到上限，强制生成最终回复")
        fallback = self._call_llm()
        final_text = fallback.content or "抱歉，任务处理超时，请尝试把问题拆解得更简单一些。"
        self.messages.append({"role": "assistant", "content": final_text})
        yield final_text

    def reset_memory(self):
        """清空对话记忆，只保留最开始的系统提示（相当于重启小智的大脑）"""
        self.messages = self.messages[:1]
        logger.info("🗑️ 对话记忆已重置")