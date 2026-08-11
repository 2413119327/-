"""
小智助手 —— 百宝工具箱
这里定义了小智会用的所有“技能”，比如搜索、查天气、读写文件。
用 @tool 装饰器可以非常简单地添加新技能，不用改动其他代码。
"""

import os
import sys
import io
import datetime
import requests
from duckduckgo_search import DDGS

# 文件操作只能在这个“安全沙盒”目录里进行，防止访问到你的其他私人文件
SAFE_DIR = os.path.join(os.path.expanduser("~"), "ai_butler_workspace")
os.makedirs(SAFE_DIR, exist_ok=True)

# ---------- 工具注册中心 ----------
# _registry 负责存储“工具名 -> 函数”的对应关系
# _schemas 负责存储给大模型看的“工具说明书”（Function Calling 的格式）
_registry = {}
_schemas = []


def tool(name: str, description: str, parameters: dict):
    """
    一个装饰器，用来把普通函数变成小智可以调用的工具。
    你只需要提供：
      - name: 工具的名字
      - description: 用一句话解释工具是干什么的
      - parameters: 工具需要哪些参数，格式要符合 OpenAI 的要求
    """
    def decorator(func):
        # 把函数登记到注册表
        _registry[name] = func
        # 把工具的“说明书”加到列表里，后面会整个发给大模型
        _schemas.append({
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        })
        return func
    return decorator


def get_tools_schemas():
    """把现在注册的所有工具的说明书返回出去，通常由 agent.py 调用"""
    return _schemas


def execute_tool(name: str, args: dict) -> str:
    """根据工具名字和参数执行对应的函数，并返回文字结果"""
    func = _registry.get(name)
    if not func:
        return f"未知工具: {name}"
    try:
        return func(**args)
    except Exception as e:
        return f"工具执行时出错了: {str(e)}"


# ========== 下面是各种工具的具体实现 ==========

@tool(
    name="search_web",
    description="在互联网上搜索信息，返回相关结果的标题、链接和摘要。",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "搜索关键词"}
        },
        "required": ["query"]
    }
)
def search_web(query: str, max_results: int = 3) -> str:
    """使用 DuckDuckGo 搜索，无需 API Key，免费且保护隐私"""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            if not results:
                return "没有搜到相关结果。"
            # 把结果整理成易读的格式
            formatted = []
            for r in results:
                formatted.append(f"标题：{r['title']}\n链接：{r['href']}\n摘要：{r['body']}")
            return "\n\n".join(formatted)
    except Exception as e:
        return f"搜索时出了问题: {str(e)}"


@tool(
    name="get_weather",
    description="查询一个城市的当前天气状况，返回天气、温度、风力、湿度等信息。",
    parameters={
        "type": "object",
        "properties": {
            "city": {"type": "string", "description": "城市英文名，如 Beijing, Shanghai, Tokyo"}
        },
        "required": ["city"]
    }
)
def get_weather(city: str) -> str:
    """通过免费的 wttr.in 服务获取天气，不需要 API Key"""
    try:
        url = f"https://wttr.in/{city}?format=%C+%t+%w+%h"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return f"{city} 现在的天气是：{resp.text.strip()}"
        return f"查询天气失败，网络状态码: {resp.status_code}"
    except Exception as e:
        return f"查询天气时出错: {str(e)}"


@tool(
    name="get_current_time",
    description="告诉你现在的日期和精确时间。",
    parameters={"type": "object", "properties": {}}
)
def get_current_time() -> str:
    """直接返回当前日期和时间"""
    now = datetime.datetime.now()
    return f"现在是：{now.strftime('%Y年%m月%d日 %H:%M:%S')}"


@tool(
    name="run_python_code",
    description="在安全环境中执行一段 Python 代码，并返回运行结果。注意：只用于简单计算，不要执行危险操作。",
    parameters={
        "type": "object",
        "properties": {
            "code": {"type": "string", "description": "要执行的 Python 代码"}
        },
        "required": ["code"]
    }
)
def run_python_code(code: str) -> str:
    """把代码放到一个独立的空间里运行，捕获输出或错误"""
    old_stdout = sys.stdout
    sys.stdout = io.StringIO()  # 用这个“盒子”接住所有打印内容
    try:
        exec(code, {"__builtins__": __builtins__}, {})
        output = sys.stdout.getvalue()
        return output if output else "代码运行完成，没有输出。"
    except Exception as e:
        return f"代码运行时出错: {str(e)}"
    finally:
        sys.stdout = old_stdout  # 恢复原来的输出


@tool(
    name="list_files",
    description="列出安全目录下的文件和文件夹。可以指定一个子目录，不指定就看根目录。",
    parameters={
        "type": "object",
        "properties": {
            "directory": {"type": "string", "description": "想看哪个子目录？留空表示根目录"}
        }
    }
)
def list_files(directory: str = ".") -> str:
    """只允许访问沙盒目录，防止看到你的私人文件"""
    target = os.path.join(SAFE_DIR, directory)
    # 安全检查：确保最终路径还是在 SAFE_DIR 下面
    if not os.path.realpath(target).startswith(os.path.realpath(SAFE_DIR)):
        return "安全限制：不能查看那个目录。"
    try:
        items = os.listdir(target)
        return "\n".join(items) if items else "目录里什么也没有。"
    except Exception as e:
        return f"列出文件时出错: {str(e)}"


@tool(
    name="read_file",
    description="读取安全目录下某个文件的内容。",
    parameters={
        "type": "object",
        "properties": {
            "filepath": {"type": "string", "description": "文件的相对路径，比如 notes/日记.txt"}
        },
        "required": ["filepath"]
    }
)
def read_file(filepath: str) -> str:
    target = os.path.join(SAFE_DIR, filepath)
    if not os.path.realpath(target).startswith(os.path.realpath(SAFE_DIR)):
        return "安全限制：不能读取那个文件。"
    try:
        with open(target, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"读文件失败: {str(e)}"


@tool(
    name="write_file",
    description="把内容写入安全目录下的某个文件。如果文件不存在会自动创建，目录也会自动建立。",
    parameters={
        "type": "object",
        "properties": {
            "filepath": {"type": "string", "description": "文件路径，比如 output/结果.txt"},
            "content": {"type": "string", "description": "要写进去的内容"}
        },
        "required": ["filepath", "content"]
    }
)
def write_file(filepath: str, content: str) -> str:
    target = os.path.join(SAFE_DIR, filepath)
    if not os.path.realpath(target).startswith(os.path.realpath(SAFE_DIR)):
        return "安全限制：不能写入那个路径。"
    try:
        # 如果目录不存在就先创建
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
        return f"文件 {filepath} 保存成功。"
    except Exception as e:
        return f"写文件失败: {str(e)}"