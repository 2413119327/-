"""
小智助手 —— 命令行入口
如果你更喜欢在终端里聊天，运行这个文件就可以了。
"""

from agent import Agent


def main():
    print("🤖 小智助手命令行模式")
    print("输入你想说的话，小智会回复你。")
    print("输入 'exit' 退出，输入 'reset' 清空记忆。")
    print("-" * 40)

    agent = Agent()

    while True:
        try:
            user_input = input("\n你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue
        if user_input.lower() == "exit":
            print("小智：再见，随时找我聊天哦～")
            break
        if user_input.lower() == "reset":
            agent.reset_memory()
            print("小智：记忆已清空，我们重新开始吧。")
            continue

        # 获取并打印小智的回复
        print("小智: ", end="", flush=True)
        response = ""
        for chunk in agent.chat(user_input):
            print(chunk, end="", flush=True)
            response += chunk
        print()  # 换行


if __name__ == "__main__":
    main()